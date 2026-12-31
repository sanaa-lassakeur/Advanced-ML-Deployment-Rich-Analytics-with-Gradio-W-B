"""Interactive inference tab. Global Analytics filters do not constrain new profiles."""
import gradio as gr
import pandas as pd
import plotly.express as px

from prediction.medal_service import MODEL_SPECS, WARNING, PROJECT, ENTITY, load_model, predict
from prediction.monitoring import monitor


def build_medal_prediction_tab():
    with gr.Tab("Medal Prediction"):
        gr.Markdown("## AI — Olympic Athlete Medallist Classification")
        gr.Markdown("Enter a hypothetical Paris 2024 profile. The analytics filters do not restrict this independent form. No height or weight is needed: both selected models use the Base feature set.")
        try:
            models = {name:load_model(name) for name in MODEL_SPECS}
        except (FileNotFoundError, ImportError, RuntimeError, ValueError) as exc:
            gr.Markdown(f"**Prediction is unavailable:** {type(exc).__name__}. Check model files, exact dependencies and checksums. Analytics remains available.")
            return
        rf = models["Random Forest"]
        countries = sorted(set.intersection(*(set(m.countries) for m in models.values())))
        disciplines = sorted(set.intersection(*(set(m.disciplines) for m in models.values())))
        genders = sorted(set.intersection(*(set(m.genders) for m in models.values())))
        model_choice = gr.Radio(["Random Forest","XGBoost"],value="Random Forest",label="Model (Random Forest recommended by CV Average Precision)")
        with gr.Row():
            gender = gr.Dropdown(genders,value="Female" if "Female" in genders else genders[0], label="Gender")
            country = gr.Dropdown(countries,value="ALG" if "ALG" in countries else countries[0],label="Country (NOC)")
            age = gr.Number(value=24,label="Age at Paris 2024",minimum=1,maximum=120)
        with gr.Row():
            sports = gr.Dropdown(disciplines,value=["Athletics"] if "Athletics" in disciplines else [disciplines[0]],multiselect=True,label="Disciplines")
            events = gr.Number(value=1,precision=0,minimum=1,label="Number of events")
        gr.Markdown("**Privacy:** monitoring records scores, class, latency, age band and counts, and optional feedback; no names, athlete codes, exact age or selected NOC/discipline. W&B online mode must be enabled intentionally by the operator.")
        button = gr.Button("Predict",variant="primary")
        result = gr.Markdown("Select inputs and click Predict.")
        with gr.Row():
            score = gr.Number(label="Raw medallist score (0–1)",interactive=False)
            threshold = gr.Number(label="Model decision threshold",interactive=False)
            latency = gr.Number(label="Inference latency (ms)",interactive=False)
        comparison = pd.DataFrame([
            {"Model":name,"CV Average Precision":spec["cv_ap"],"Test Average Precision":spec["test_ap"],
             "Test ROC-AUC":spec["roc_auc"],"Test F1":spec["f1"],"Test Accuracy":spec["accuracy"]}
            for name,spec in MODEL_SPECS.items()])
        gr.Markdown("### Held-out test metrics (reported by Sanaa)")
        gr.Dataframe(value=comparison,interactive=False)
        with gr.Accordion("Prediction explanation and limitations",open=True):
            gr.Markdown("Global feature importance describes the fitted model, not the individual athlete. Importance methods differ between models. Sensitivity displays hypothetical one-variable changes only; it is not a causal explanation.")
            importance = gr.Plot(label="Global feature importance")
            sensitivity = gr.Dataframe(headers=["Hypothetical change","New score","Score change"],interactive=False)
            gr.Markdown(WARNING)
        with gr.Accordion("W&B inference monitoring",open=True):
            tracking = gr.Markdown(f"Current mode: **{monitor.mode}**. [Training project](https://wandb.ai/{ENTITY}/{PROJECT}).")
            feedback = gr.Radio(["Helpful","Not helpful"],label="Optional feedback",value=None)
            send_feedback = gr.Button("Submit feedback")
            feedback_ack = gr.Markdown("")
        state=gr.State(None)

        def run_prediction(name,g,c,a,d,e):
            try:
                outcome=predict(name,g,c,a,d,e)
                prediction_id,status=monitor.record_prediction(outcome,a,e,len(d))
                label="Medallist (positive class)" if outcome["class"] else "Non-medallist (negative class)"
                text=(f"### Model decision: **{label}**\n"
                      f"Raw score: **{outcome['score']:.2%}** · "
                      f"Threshold: **{outcome['threshold']:.8f}**\n\n"
                      f"Model version: `{outcome['version']}`. "
                      "The raw score is not a calibrated forecast.")
                chart=px.bar(outcome["importance"].sort_values("Global importance"),x="Global importance",y="Feature group",
                    orientation="h",template="plotly_white",title=f"{name} — global feature importance")
                return text,outcome["score"],outcome["threshold"],round(outcome["latency_ms"],2),chart,outcome["sensitivity"],status,{"model":name,"id":prediction_id},None,""
            except ValueError as exc:
                return f"**Invalid input:** {exc}",None,None,None,None,None,"No valid prediction logged.",None,None,""
            except Exception:
                monitor.record_error(name)
                return "**Prediction failed.** Verify model files and installed versions.",None,None,None,None,None,"Technical error recorded.",None,None,""
        button.click(run_prediction,inputs=[model_choice,gender,country,age,sports,events],
            outputs=[result,score,threshold,latency,importance,sensitivity,tracking,state,feedback,feedback_ack],
            api_name="predict_medal")
        def submit(value,current):
            if value not in ("Helpful","Not helpful"):
                return "Select whether the prediction was helpful."
            if not current:
                return "Make a prediction first."
            return monitor.record_feedback(current["model"],current["id"],value=="Helpful")
        send_feedback.click(submit,inputs=[feedback,state],outputs=feedback_ack,api_name="prediction_feedback")
