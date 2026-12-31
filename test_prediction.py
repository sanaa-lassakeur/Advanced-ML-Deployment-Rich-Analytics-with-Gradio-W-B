"""Reproduce the exact fictitious profile displayed in Sanaa's executed notebooks.
Use --offline-wandb to exercise the SDK locally, never online in this test.
"""
import argparse
import json
from pathlib import Path
import tempfile
import math

from prediction.medal_service import MODEL_SPECS, load_model, predict
from prediction.monitoring import Monitoring

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--offline-wandb",action="store_true",help="Create test runs locally, without uploading")
    args=parser.parse_args()
    # Preserve the offline logs so the tester can inspect them if requested.
    directory=Path("runtime")/"test_offline" if args.offline_wandb else Path(tempfile.mkdtemp(prefix="medal-prediction-test-"))
    monitor=Monitoring(directory=directory,mode="offline" if args.offline_wandb else "disabled")
    expected={"Random Forest":0.08125,"XGBoost":0.2575192451477051}
    try:
        for name, recorded in expected.items():
            result=predict(name,"Female","FRA",25,["Swimming"],2)
            assert math.isclose(result["score"],recorded,rel_tol=0,abs_tol=1e-6), (name,result["score"])
            assert result["class"]==0 and result["threshold"]==MODEL_SPECS[name]["threshold"]
            assert len(result["importance"])==5 and len(result["sensitivity"])==2
            event_id,status=monitor.record_prediction(result,25,2,1)
            assert "failed" not in status.lower(),status
            if args.offline_wandb:
                assert status.startswith("Offline W&B"),status
            assert "Feedback recorded" in monitor.record_feedback(name,event_id,True)
            assert "already" in monitor.record_feedback(name,event_id,True)
            print(f"{name}: score={result['score']:.8f}, threshold={result['threshold']:.8f}, class={result['class']}; {status}")
        try:
            predict("Random Forest","Female","NOT_A_NOC",24,["Athletics"],1)
        except ValueError:
            pass
        else:
            raise AssertionError("Unknown NOC should be rejected")
        if not args.offline_wandb:
            rows=[json.loads(line) for line in (directory/"inference_events.jsonl").read_text().splitlines()]
            assert len(rows)==4
            assert set(row["event"] for row in rows)=={"prediction","feedback"}
        print("Prediction + monitoring smoke checks passed.")
    finally:
        monitor.close()

if __name__=="__main__":
    main()
