# Hair Loss Prediction and Classification

Flask graduation project for local demonstrations. The CNN classifies scalp images. Random Forest and SVM independently estimate questionnaire risk (High, Low, Medium). The results are for research and are not a medical diagnosis.

## Start on Windows with Python 3.10

From the cloned repository root in PowerShell, run the following once.

```powershell
py -3.10 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe smoke_test.py
```

Run `Start-Hairloss.cmd` and open http://127.0.0.1:5050/hair-analysis. The first prediction can take a minute. Use a sample you have permission to process. Records are held in memory and disappear on restart. Keep this demo on localhost.

## Project guide

- [Application](app.py) and [prediction service](services/model_service.py)
- [Trained models and fitted SVM scaler](Models/Models)
- [Training scripts and graphs notebook](training)
- [Random Forest report](results/rf/classification_report.txt), [SVM report](results/svm/classification_report.txt) and [CNN report](results/cnn/classification_report.txt)

The demo uses the 50-epoch CNN. The historical CNN evaluation script loads the 100-epoch checkpoint. Dashboard accuracy values are configured constants and do not independently verify the deployed checkpoint. The stress slider maps 1-3 to Low, 4-6 to Medium and 7-10 to High.

## Reproducing the training experiments

Training is optional. Supply your own authorized dataset locally. The original raw records and images are excluded. Start from the repository root with the virtual environment active. Training writes to saved_models/ and replaces experiment files in results/. It leaves the deployed models in Models/Models/ unchanged.

1. Place hair_loss_lifestyle_dataset.csv in dataset/structured_data/ with columns age, gender, stress_level, smoking, family_history, diet_quality, sleep_hours and risk_level. Run `python training/train_rf.py` and `python training/train_svm.py`.
2. Under dataset/images/ create train, validation and test directories, each containing alopecia_areata, androgenetic_alopecia and normal subdirectories.
3. Run the scripts in training/ from the repository root in order using Python. Start with train_cnn.py, then fine_tune_cnn.py, experiment3_cnn.py and test_cnn.py.
4. Open training/graphs.ipynb in Jupyter with training/ as the working directory. Saved notebook outputs have been removed for privacy.
