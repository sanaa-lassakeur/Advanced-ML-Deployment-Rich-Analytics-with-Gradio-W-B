"""Local-first inference telemetry; opt-in W&B online/offline tracking.

No names, athlete IDs, exact age, gender, NOC or discipline names are logged.
The live predicted-positive rate is compared with the same model's held-out
test rate. It is an indicator of distribution change, not an accuracy metric.
"""
from datetime import datetime, timezone
from pathlib import Path
import atexit
import json
import os
import threading
import uuid

import numpy as np

from .medal_service import MODEL_SPECS, ENTITY, PROJECT, ROOT, sha256, load_model

PROJECT_LINK = f"https://wandb.ai/{ENTITY}/{PROJECT}"
RUNTIME = ROOT / "runtime"


class Monitoring:
    def __init__(self, directory=RUNTIME, mode=None):
        self.directory = Path(directory)
        self.mode = (mode or os.environ.get("WANDB_MODE", "disabled")).lower()
        if self.mode not in ("online", "offline", "disabled"):
            self.mode = "disabled"
        self.lock = threading.RLock()
        self.runs = {}
        self.statuses = {}
        self.stats = {name: {"count":0, "positives":0, "latency_sum":0.,
                             "errors":0, "feedback_count":0, "helpful":0,
                             "bins":np.zeros(10,dtype=int)}
                      for name in MODEL_SPECS}
        self.feedback_ids = set()
        self.session = uuid.uuid4().hex[:12]

    def _local(self, event):
        payload = dict(event, session=self.session, timestamp=datetime.now(timezone.utc).isoformat())
        try:
            self.directory.mkdir(parents=True, exist_ok=True)
            with (self.directory / "inference_events.jsonl").open("a", encoding="utf-8") as f:
                f.write(json.dumps(payload, ensure_ascii=False, allow_nan=False)+"\n")
            return True
        except OSError:
            return False

    def _run(self, name):
        if self.mode == "disabled":
            return None
        if name in self.runs:
            return self.runs[name]
        if self.statuses.get(name, "").startswith("Unavailable"):
            return None
        try:
            os.environ.setdefault("WANDB_DISABLE_CODE", "true")
            os.environ.setdefault("WANDB_DISABLE_GIT", "true")
            import wandb
            self.directory.mkdir(parents=True, exist_ok=True)
            spec = MODEL_SPECS[name]
            entity = os.environ.get("WANDB_ENTITY", ENTITY)
            project = os.environ.get("WANDB_PROJECT", PROJECT)
            reference = spec["test_predicted_positive"] / spec["test_n"]
            run = wandb.init(entity=entity, project=project, job_type="inference",
                group=f"gradio-inference-{name.lower().replace(' ', '-')}",
                name=f"gradio-{name.lower().replace(' ', '-')}-{self.session}",
                mode=self.mode, reinit="create_new", dir=str(self.directory),
                config={"model":name, "version":spec["artifact"], "sha256":spec["sha256"],
                        "threshold":spec["threshold"], "label_mode":"presence",
                        "reference_predicted_positive_rate":reference,
                        "reference_source":"held-out test predictions; notebook confusion matrix"},
                settings=wandb.Settings(init_timeout=20))
            self.runs[name] = run
            state = "Offline W&B (stored locally)" if self.mode == "offline" else "Online W&B"
            if self.mode == "online":
                # Link the exact artifact only after checking that its
                # pipeline bytes match the local model used for predictions.
                try:
                    qualified = f"{ENTITY}/{PROJECT}/{spec['artifact']}"
                    artifact = wandb.Api(timeout=20).artifact(qualified, type="model")
                    downloaded = artifact.get_entry(spec["file"]).download(
                        root=str(self.directory / "artifact_check" / spec["folder"]))
                    verified = sha256(downloaded) == spec["sha256"]
                    if not verified:
                        raise ValueError("Artifact checksum mismatch")
                    run.use_artifact(qualified, type="model")
                    run.summary["artifact_verified"] = True
                    state += " · artifact verified"
                except Exception:
                    run.summary["artifact_verified"] = False
                    state += " · artifact lineage not verified"
            self.statuses[name] = state
            return run
        except Exception:
            self.statuses[name] = "Unavailable W&B; local monitoring continues"
            return None

    def _log(self, name, event):
        saved = self._local(event)
        run = self._run(name)
        if run is not None:
            try:
                import wandb
                stats = self.stats[name]
                metrics = {k:v for k,v in event.items() if isinstance(v,(int,float,bool))}
                metrics["event/type"] = event["event"]
                if "prediction_id" in event:
                    metrics["query/id"] = event["prediction_id"]
                if event["event"] == "prediction":
                    metrics["live/score_histogram"] = wandb.Histogram(
                        np_histogram=(stats["bins"], np.linspace(0.,1.,11)))
                run.log(metrics)
            except Exception:
                self.statuses[name] = "W&B logging error; local monitoring continues"
        status = self.statuses.get(name, "Local monitoring only (W&B disabled)")
        if not saved:
            status += " · local journal write failed"
        return status

    def record_prediction(self, result, age, nb_events, n_disciplines):
        name = result["model"]
        with self.lock:
            stats = self.stats[name]
            stats["count"] += 1
            stats["positives"] += result["class"]
            stats["latency_sum"] += result["latency_ms"]
            stats["bins"][min(9,int(result["score"]*10))] += 1
            positive_rate=stats["positives"]/stats["count"]
            spec=MODEL_SPECS[name]
            reference=spec["test_predicted_positive"]/spec["test_n"]
            prediction_id=uuid.uuid4().hex
            event={"event":"prediction","model":name,"version":result["version"],
                "prediction_id":prediction_id,"prediction/score":result["score"],
                "prediction/class":result["class"],"prediction/threshold":result["threshold"],
                "system/inference_latency_ms":result["latency_ms"],
                "system/mean_inference_latency_ms":stats["latency_sum"]/stats["count"],
                "live/predictions":stats["count"],"live/predicted_positive_rate":positive_rate,
                "reference/predicted_positive_rate":reference,
                "drift/positive_rate_delta":positive_rate-reference,
                "query/age_band_lower":int(float(age)//10)*10,"query/event_count":int(nb_events),
                "query/discipline_count":int(n_disciplines)}
            status=self._log(name,event)
            return prediction_id,status

    def record_error(self, name):
        if name not in self.stats:
            return
        with self.lock:
            self.stats[name]["errors"]+=1
            self._log(name,{"event":"error","model":name,"system/errors":self.stats[name]["errors"]})

    def record_feedback(self, name, prediction_id, helpful):
        if name not in self.stats or not prediction_id:
            return "Make a prediction first."
        with self.lock:
            if prediction_id in self.feedback_ids:
                return "Feedback already recorded."
            self.feedback_ids.add(prediction_id)
            stats=self.stats[name]
            stats["feedback_count"]+=1
            stats["helpful"]+=int(helpful)
            state=self._log(name,{"event":"feedback","model":name,"prediction_id":prediction_id,
                "feedback/helpful":int(helpful),"feedback/count":stats["feedback_count"],
                "feedback/helpful_rate":stats["helpful"]/stats["feedback_count"]})
            return f"Feedback recorded. {state}"

    def close(self):
        with self.lock:
            for run in self.runs.values():
                try:
                    run.finish()
                except Exception:
                    pass
            self.runs.clear()


monitor = Monitoring()
atexit.register(monitor.close)
