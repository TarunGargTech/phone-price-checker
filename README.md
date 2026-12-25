# Smartphone Price & Fraud Checker

An interactive web application built with **Python**, **Streamlit**, and **XGBoost** that estimates a fair market price for a smartphone based on its specifications and helps flag potentially suspicious or overpriced listings.

## Features
- Predicts smartphone market price from key hardware specifications (RAM, storage, camera, battery, and more)
- Helps identify potentially suspicious asking prices
- Clean, interactive Streamlit web interface
- Uses a saved XGBoost model (`model.json`) for reliable loading without pickle serialization warnings

## Tech Stack
- **Python 3.13**
- **Streamlit** (web interface)
- **XGBoost** (machine learning model)
- **Scikit-learn** (supporting ML utilities)

## Project Structure
```text
phone-price-checker/
├── app.py                  # Main Streamlit web application
├── model.json              # Saved XGBoost model
└── README.md               # Project documentation
