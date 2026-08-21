# World Housing Price Predictor

A desktop Python project for estimating house prices in USD. Select a country and its state/region and city controls update automatically. The country selector includes all ISO countries; common countries have curated region/city lists, and every other country supports a fallback region and custom city.

## Run it

```bash
cd "data science and ml project"
python3 -m pip install -r requirements.txt
python3 app.py
```

## Real predictions

The app opens with a clearly labelled synthetic demo model so it works immediately. It is **not** a source of market prices. For real estimates, click **Train with a real CSV** and choose data containing these columns:

`country, region, city, area_sqm, bedrooms, bathrooms, age_years, property_type, parking, price_usd`

The model uses NumPy/Pandas for data preparation, scikit-learn regression for pricing and Logistic Regression for an educational market-tier score, Matplotlib for the range chart, and imports PyTorch so it is ready for an optional neural-network experiment.
