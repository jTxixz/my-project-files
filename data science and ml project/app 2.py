"""World Housing Price predictor — local desktop project."""
from __future__ import annotations

import importlib.util
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import torch
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.linear_model import LinearRegression, LogisticRegression
from sklearn.metrics import mean_absolute_error
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder

_locations_path = Path(__file__).with_name("locations 2.py")
_locations_spec = importlib.util.spec_from_file_location("locations", _locations_path)
_locations = importlib.util.module_from_spec(_locations_spec)
_locations_spec.loader.exec_module(_locations)
FALLBACK_CITY = _locations.FALLBACK_CITY
LOCATIONS = _locations.LOCATIONS
all_country_names = _locations.all_country_names
locations_for = _locations.locations_for

FEATURES = ["country", "region", "city", "area_sqm", "bedrooms", "bathrooms", "age_years", "property_type", "parking"]
COUNTRIES = all_country_names()


def make_demo_data(rows: int = 4500, seed: int = 7) -> pd.DataFrame:
    """Creates labelled *demo* listings, not market data."""
    rng = np.random.default_rng(seed)
    countries = list(LOCATIONS)
    base = {"United States": 4200, "United Kingdom": 5000, "Singapore": 11000,
            "Australia": 5400, "Canada": 4100, "Japan": 3600, "Germany": 3900,
            "France": 4500, "India": 950, "Myanmar": 650, "Vietnam": 1200,
            "Thailand": 1800, "Brazil": 1500, "Nigeria": 700, "United Arab Emirates": 4600}
    records = []
    for _ in range(rows):
        country = rng.choice(countries)
        region = rng.choice(list(LOCATIONS[country]))
        city = rng.choice(LOCATIONS[country][region])
        area = float(rng.integers(35, 340))
        beds = int(np.clip(round(area / 45 + rng.normal()), 1, 8))
        baths = int(np.clip(round(beds * .75 + rng.normal()), 1, 7))
        age = int(rng.integers(0, 65))
        kind = rng.choice(["Apartment", "House", "Condo", "Villa"], p=[.45, .30, .18, .07])
        parking = int(rng.integers(0, 3))
        city_factor = 1.45 if city in {"London", "New York City", "Singapore", "Paris", "Sydney", "San Francisco", "Dubai", "Tokyo"} else 1
        type_factor = {"Apartment": 1, "House": 1.12, "Condo": 1.08, "Villa": 1.35}[kind]
        price = max(25000, area * base.get(country, 2000) * city_factor * type_factor * (1 - age * .003) + parking * 18000 + rng.normal(0, 40000))
        records.append([country, region, city, area, beds, baths, age, kind, parking, price])
    return pd.DataFrame(records, columns=FEATURES + ["price_usd"])


class HousingModel:
    def __init__(self):
        self.model = None
        self.mae = None
        self.fit(make_demo_data())

    def fit(self, data: pd.DataFrame):
        required = set(FEATURES + ["price_usd"])
        missing = required - set(data.columns)
        if missing:
            raise ValueError("CSV is missing: " + ", ".join(sorted(missing)))
        data = data[FEATURES + ["price_usd"]].dropna().copy()
        x_train, x_test, y_train, y_test = train_test_split(data[FEATURES], data.price_usd, test_size=.2, random_state=42)
        categorical = ["country", "region", "city", "property_type"]
        # Histogram gradient boosting expects dense features; the location list is
        # intentionally compact enough that a dense one-hot representation is safe.
        prep = ColumnTransformer([("categories", OneHotEncoder(handle_unknown="ignore", sparse_output=False), categorical)], remainder="passthrough")
        self.model = Pipeline([("prep", prep), ("regressor", HistGradientBoostingRegressor(max_iter=180, learning_rate=.08, random_state=42))])
        self.model.fit(x_train, y_train)
        self.mae = mean_absolute_error(y_test, self.model.predict(x_test))

        # Educational companion models: linear regression and logistic market-tier classifier.
        # They demonstrate the requested algorithms while the gradient model is used for pricing.
        self.linear_baseline = Pipeline([("prep", prep), ("regressor", LinearRegression())]).fit(x_train, y_train)
        self.market_tier = Pipeline([("prep", prep), ("classifier", LogisticRegression(max_iter=500, solver="liblinear"))]).fit(
            x_train, (y_train > y_train.median()).astype(int)
        )

    def predict(self, values: dict) -> tuple[float, float]:
        frame = pd.DataFrame([values], columns=FEATURES)
        price = float(self.model.predict(frame)[0])
        premium = float(self.market_tier.predict_proba(frame)[0, 1])
        return max(price, 0), premium


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("World Housing Price Predictor")
        self.geometry("980x700")
        self.minsize(900, 630)
        self.model = HousingModel()
        self.vars = {name: tk.StringVar() for name in FEATURES}
        self.vars.update({"country": tk.StringVar(value="Myanmar"), "region": tk.StringVar(), "city": tk.StringVar(), "property_type": tk.StringVar(value="Apartment"), "parking": tk.StringVar(value="1")})
        self._build()
        self.update_regions()

    def _build(self):
        outer = ttk.Frame(self, padding=22)
        outer.pack(fill="both", expand=True)
        ttk.Label(outer, text="World Housing Price Predictor", font=("Arial", 22, "bold")).grid(row=0, column=0, sticky="w")
        ttk.Label(outer, text="Choose a country first — its regions and cities update automatically. Prices are shown in USD.", foreground="#555").grid(row=1, column=0, columnspan=3, sticky="w", pady=(3, 18))
        form = ttk.LabelFrame(outer, text="Property details", padding=16)
        form.grid(row=2, column=0, sticky="nsew", padx=(0, 16))
        outer.columnconfigure(0, weight=1); outer.columnconfigure(1, weight=1); outer.rowconfigure(2, weight=1)
        self._combo(form, "Country", "country", COUNTRIES, 0, self.update_regions)
        self._combo(form, "State / Region", "region", [], 1, self.update_cities)
        self._combo(form, "City", "city", [], 2)
        self._entry(form, "Area (m²)", "area_sqm", 3, "90")
        self._entry(form, "Bedrooms", "bedrooms", 4, "2")
        self._entry(form, "Bathrooms", "bathrooms", 5, "1")
        self._entry(form, "Property age (years)", "age_years", 6, "8")
        self._combo(form, "Property type", "property_type", ["Apartment", "House", "Condo", "Villa"], 7)
        self._combo(form, "Parking spaces", "parking", ["0", "1", "2"], 8)
        self.custom_city = ttk.Entry(form)
        self.custom_city.grid(row=10, column=0, sticky="ew")
        ttk.Button(form, text="Predict price", command=self.predict).grid(row=11, column=0, sticky="ew", pady=(16, 5))
        ttk.Button(form, text="Train with a real CSV", command=self.load_csv).grid(row=12, column=0, sticky="ew")
        form.columnconfigure(0, weight=1)

        panel = ttk.LabelFrame(outer, text="Prediction", padding=18)
        panel.grid(row=2, column=1, sticky="nsew")
        self.price_label = ttk.Label(panel, text="Enter details and predict", font=("Arial", 20, "bold"))
        self.price_label.pack(anchor="w", pady=(3, 8))
        self.detail_label = ttk.Label(panel, text=f"Demo model MAE: ${self.model.mae:,.0f}", wraplength=340, justify="left")
        self.detail_label.pack(anchor="w")
        self.figure, self.axis = plt.subplots(figsize=(4.5, 3.2), dpi=100)
        self.canvas = FigureCanvasTkAgg(self.figure, panel)
        self.canvas.get_tk_widget().pack(fill="both", expand=True, pady=(18, 0))
        self._plot(0)

    def _combo(self, parent, label, key, choices, row, callback=None):
        ttk.Label(parent, text=label).grid(row=row * 2, column=0, sticky="w", pady=(4, 1))
        box = ttk.Combobox(parent, textvariable=self.vars[key], values=choices, state="readonly")
        box.grid(row=row * 2 + 1, column=0, sticky="ew")
        setattr(self, f"{key}_box", box)
        if callback: box.bind("<<ComboboxSelected>>", lambda _event: callback())

    def _entry(self, parent, label, key, row, default):
        self.vars[key].set(default)
        ttk.Label(parent, text=label).grid(row=row * 2, column=0, sticky="w", pady=(4, 1))
        ttk.Entry(parent, textvariable=self.vars[key]).grid(row=row * 2 + 1, column=0, sticky="ew")

    def update_regions(self):
        country = self.vars["country"].get()
        places = locations_for(country)
        regions = list(places)
        self.region_box.configure(values=regions)
        self.vars["region"].set(regions[0])
        self.update_cities()

    def update_cities(self):
        country, region = self.vars["country"].get(), self.vars["region"].get()
        places = locations_for(country)
        cities = places.get(region) or places[next(iter(places))]
        self.city_box.configure(values=cities)
        self.vars["city"].set(cities[0])

    def predict(self):
        try:
            values = {name: self.vars[name].get() for name in FEATURES}
            values.update({"area_sqm": float(values["area_sqm"]), "bedrooms": int(values["bedrooms"]), "bathrooms": int(values["bathrooms"]), "age_years": int(values["age_years"]), "parking": int(values["parking"])})
            if values["city"] == FALLBACK_CITY and self.custom_city.get().strip(): values["city"] = self.custom_city.get().strip()
            if min(values["area_sqm"], values["bedrooms"], values["bathrooms"]) <= 0 or values["age_years"] < 0: raise ValueError
            price, premium = self.model.predict(values)
        except (ValueError, TypeError):
            messagebox.showerror("Check the values", "Use positive numbers for area, bedrooms and bathrooms, and a non-negative age.")
            return
        self.price_label.configure(text=f"${price:,.0f} USD")
        self.detail_label.configure(text=f"Estimated price for {values['city']}, {values['region']}, {values['country']}\nPremium-market probability: {premium:.0%}\nModel test MAE: ${self.model.mae:,.0f}")
        self._plot(price)

    def _plot(self, price):
        self.axis.clear()
        if price:
            values = [price * .88, price, price * 1.12]
            self.axis.bar(["Lower range", "Estimate", "Upper range"], values, color=["#9bbce6", "#2b6cb0", "#9bbce6"])
            self.axis.set_ylabel("USD")
            self.axis.ticklabel_format(axis="y", style="plain")
            self.axis.set_title("Illustrative ±12% range")
        else:
            self.axis.text(.5, .5, "Your estimated range will appear here", ha="center", va="center")
            self.axis.set_axis_off()
        self.figure.tight_layout(); self.canvas.draw()

    def load_csv(self):
        path = filedialog.askopenfilename(title="Choose housing data", filetypes=[("CSV files", "*.csv")])
        if not path: return
        try:
            self.model.fit(pd.read_csv(path))
            self.detail_label.configure(text=f"Real CSV loaded successfully. Test MAE: ${self.model.mae:,.0f}")
            messagebox.showinfo("Model trained", "Your model was retrained using the selected CSV.")
        except Exception as exc:
            messagebox.showerror("Could not train", f"CSV needs these columns:\n{', '.join(FEATURES + ['price_usd'])}\n\n{exc}")


if __name__ == "__main__":
    App().mainloop()
