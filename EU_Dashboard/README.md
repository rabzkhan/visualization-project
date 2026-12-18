# EU electricity dashboard

From this extracted folder, use Python 3.11 or 3.12 and run

    python -m pip install -r requirements.txt
    python test_dashboard.py
    python main.py

Open http://127.0.0.1:8050/ in a browser. The Plotly geography layer needs internet access to load map boundaries. Clear the countries field to restore all countries.

The shared range and country controls update all four sections. RQ1 uses each country's mean annual renewable share. RQ2 uses equally weighted national shares and ranks changes in percentage points between endpoints. RQ3 computes Pearson correlations separately each year across selected countries with a minimum of three and nonconstant measures. RQ4 compares mean renewable, fossil and nuclear shares in percentage points. Changing k changes cluster assignments, not pairwise distances. Changing the reference country updates the ranking. The 53 missing wind values remain missing and are outside these calculations.

Analysis/data_modelling.py contains the cleaning and calculations. The four analysis_rq modules return Plotly figures. main.py defines the layout and callbacks. The original notebook is retained separately for exploration.
