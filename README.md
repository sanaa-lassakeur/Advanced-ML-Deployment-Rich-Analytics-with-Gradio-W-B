# 🏅 Advanced ML Deployment – Rich Analytics with Gradio
## Paris 2024 Olympic Games: Data Analysis and Machine Learning

<p align="center">
  <b>Software Engineering for Data Science (SEDS)</b><br>
  Academic Year 2026–2027<br>
  École Supérieure en Informatique – Sidi Bel Abbès
</p>

---

## 📌 Project Overview

This project focuses on the exploration, analysis, visualization, and predictive modeling of the **Paris 2024 Summer Olympic Games dataset**.

The main objective is to develop an interactive analytical application using **Gradio**, combining statistical analysis, data visualization, and Machine Learning techniques.

The project also investigates the prediction of Olympic medal achievement by comparing two classification algorithms: **Random Forest** and **XGBoost**.

## 🎯 Project Objectives

- Collect, clean, and preprocess Olympic datasets.
- Explore athlete demographics and participation statistics.
- Analyze countries, sports, disciplines, events, and competition results.
- Study Olympic medal distributions and performance indicators.
- Develop predictive models for medal achievement.
- Compare Random Forest and XGBoost using evaluation metrics.
- Build an interactive dashboard using Gradio.
- Present analytical results through interactive visualizations.

## 📊 Dataset Description

The project uses data from the Paris 2024 Summer Olympic Games.

| Indicator | Value |
|---|---:|
| Athletes | 11,113 |
| Countries / NOCs | 206 |
| Sports | 45 |
| Disciplines | 45 |
| Competition Events | 329 |
| Competition Result Records | 21,316 |
| Individual Medal Records | 426 |

The medal records include:
- 🥇 Gold: 144
- 🥈 Silver: 140
- 🥉 Bronze: 142

## 🔍 Statistical Analysis and Visualization

The analytical component provides several perspectives on Olympic participation and performance.

Main analyses include:

- General Olympic KPIs.
- Athlete demographic analysis.
- Gender distribution.
- Age distribution and statistical comparisons.
- Athlete participation by country and sport.
- Competition results exploration.
- Medal distribution and medal-related statistics.
- Interactive charts and visualizations using Plotly.

## 🤖 Machine Learning

### Classification Objective

The Machine Learning component aims to predict whether an athlete obtains an Olympic medal.

Two classification algorithms are evaluated:

1. Random Forest
2. XGBoost

### Results Interpretation

Random Forest achieves better predictive performance across most evaluation metrics, including ROC-AUC, precision, recall, F1-score, and Brier score.

XGBoost offers advantages in computational efficiency and pipeline size.

Based on these experimental results, **Random Forest is the best-performing model**, while XGBoost remains a lighter and faster alternative.

## 📈 Experiment Tracking and Model Monitoring – Weights & Biases (W&B)

## 📊 Machine Learning Experiment Tracking – Weights & Biases

We used **Weights & Biases (W&B)** to track and organize our Machine Learning experiments. It helped us monitor evaluation metrics, compare Random Forest and XGBoost models, and organize experimental results.

🔗 **[Access our W&B Workspace](https://forge.coreweave.com/wandb/s-lassakeur-cole-sup-rieure-en-informatique-sidi-bel-abbes/seds-paris2024-medal-predictor?nw=nwuserabenzaamia)**

W&B contributes to a more transparent and organized Machine Learning experimentation workflow.

### Main Features

- **Experiment Tracking:** Recording and organizing Machine Learning experiments.
- **Hyperparameter Tracking:** Monitoring model configurations and hyperparameter values.
- **Performance Monitoring:** Tracking evaluation metrics such as Accuracy, Precision, Recall, F1-score, ROC-AUC, and other relevant metrics.
- **Model Comparison:** Comparing Random Forest and XGBoost experiments.
- **Visualization:** Visualizing experiment metrics and performance evolution through W&B dashboards.
- **Reproducibility:** Keeping experiment configurations and results organized for future analysis.

### Role in This Project

Weights & Biases supports the Machine Learning workflow by providing a centralized environment to monitor experiments and compare model performance.

It complements Scikit-learn and XGBoost by making the experimental process more organized, transparent, and reproducible.

**Tool:** [Weights & Biases](https://wandb.ai/)

## 🖥️ Interactive Dashboard – Gradio

The project integrates an interactive dashboard developed with Gradio.

Its main functionalities include:

- Global filters for Country/NOC, Sport, and Medal Type.
- Dynamic Olympic KPIs.
- Athlete profile exploration.
- Demographic statistics and visualizations.
- Gender and age distribution analysis.
- Country and sport comparisons.
- Competition results exploration.
- Medal-related information.
- Interactive analytical visualizations.

## 🛠️ Technologies Used

| Technology | Purpose |
|---|---|
| Python | Main programming language |
| Pandas | Data manipulation |
| NumPy | Numerical computing |
| Scikit-learn | Machine Learning |
| XGBoost | Gradient boosting classification |
| Plotly | Interactive visualizations |
| Gradio | Interactive dashboard |
| Matplotlib | Statistical visualization |
| Git & GitHub | Version control and collaboration |

## ⚙️ Installation and Execution

### 1. Clone the repository

```bash
git clone https://github.com/sanaa-lassakeur/Advanced-ML-Deployment-Rich-Analytics-with-Gradio-W-B.git
```

### 2. Navigate to the project directory

```bash
cd Advanced-ML-Deployment-Rich-Analytics-with-Gradio-W-B
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Run the application

Execute the main Gradio application using the appropriate entry-point Python file:

```bash
python app.py
```

*Note: The execution command should match the actual application entry point in the repository.*

## 🚀 Live Demo – Interactive Gradio Application

The project is deployed and accessible online through Render.

**🌐 Access the Interactive Dashboard:**

👉 [Advanced ML Deployment – Rich Analytics with Gradio](https://advanced-ml-deployment-rich-analytics.onrender.com/)

Explore the interactive application to discover Olympic statistics, athlete profiles, data visualizations, medal analysis, and Machine Learning results.

**Deployment Platform:** Render

## 👩‍💻 Project Team

This project was developed collaboratively by:

1. **Labed Malak Nour Elhouda**
2. **Lassakeur Sanaa**
3. **Benzaamia Anfel**

**Module:** Software Engineering for Data Science (SEDS)  
**Academic Year:** 2026–2027  
**Institution:** École Supérieure en Informatique – Sidi Bel Abbès, Algeria.

## 📈 Conclusion

This project demonstrates the integration of data engineering, statistical analysis, interactive visualization, and Machine Learning within a real-world sports analytics application.

By combining Olympic data exploration with predictive modeling and Gradio deployment, the project provides an interactive environment for understanding athlete participation and investigating medal achievement.

The comparison between Random Forest and XGBoost highlights the importance of evaluating predictive performance alongside computational efficiency.

---

## 🔗 Repository

**GitHub:**  
https://github.com/sanaa-lassakeur/Advanced-ML-Deployment-Rich-Analytics-with-Gradio-W-B

---

<p align="center">
  <b>Advanced ML Deployment – Rich Analytics with Gradio</b><br>
  SEDS Project – Academic Year 2026–2027
</p>
