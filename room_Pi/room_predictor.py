# =============================================================================
# CUSTOM ENHANCEMENT: AI Occupancy Prediction (ML-based room usage forecasting)
# =============================================================================
# Uses a Random Forest Classifier trained on historical booking patterns to
# predict whether the room is likely to be occupied in the next hour.
# Also uses an Isolation Forest on sensor readings to detect environmental
# anomalies that may indicate unauthorised use or equipment faults.
#
# Both models run entirely on the Raspberry Pi (no external API needed).
# Libraries: scikit-learn, numpy
# =============================================================================

import numpy as np
from datetime import datetime
from sklearn.ensemble import RandomForestClassifier, IsolationForest
from sklearn.preprocessing import StandardScaler

from room_logger import log_event


# ---------------------------------------------------------------------------
# Synthetic historical booking data
# In a real deployment this would be fetched from the Master Pi database via
# socket. The data below mimics a typical university timetable: rooms are
# heavily used 9am-5pm on weekdays and rarely used evenings/weekends.
# ---------------------------------------------------------------------------
def _generate_training_data():
    """
    Generate synthetic historical occupancy data.

    Features per sample:
      [hour_of_day, day_of_week, minute_bucket]

    Labels:
      0 = not occupied, 1 = occupied
    """
    np.random.seed(42)
    X, y = [], []

    for _ in range(1200):
        day = np.random.randint(0, 7)         # 0=Monday … 6=Sunday
        hour = np.random.randint(0, 24)
        minute_bucket = np.random.randint(0, 6)   # 0-9, 10-19, …, 50-59

        # Weekday peak hours: 9am-6pm → high probability of occupancy
        if day < 5 and 9 <= hour < 18:
            prob = 0.80
        # Weekday early morning / late evening
        elif day < 5 and (7 <= hour < 9 or 18 <= hour < 21):
            prob = 0.25
        # Weekend daytime: occasional bookings
        elif day >= 5 and 10 <= hour < 16:
            prob = 0.30
        else:
            prob = 0.04

        label = 1 if np.random.random() < prob else 0
        X.append([hour, day, minute_bucket])
        y.append(label)

    return np.array(X), np.array(y)


# ---------------------------------------------------------------------------
# OccupancyPredictor  — Random Forest
# ---------------------------------------------------------------------------
class OccupancyPredictor:
    """
    Predicts room occupancy for the next hour using a Random Forest
    trained on historical booking patterns.

    ENHANCEMENT — Novel element:
      Applies ML inference directly on the Room Pi at runtime, turning
      passive sensor hardware into a smart scheduling assistant.
    """

    def __init__(self):
        self._model = RandomForestClassifier(
            n_estimators=100,
            max_depth=6,
            random_state=42
        )
        self._scaler = StandardScaler()
        self._trained = False
        self._train()

    def _train(self):
        """Train the classifier on synthetic historical data."""
        X, y = _generate_training_data()
        X_scaled = self._scaler.fit_transform(X)
        self._model.fit(X_scaled, y)
        self._trained = True
        log_event("[AI] OccupancyPredictor trained on historical booking data.")

    def _features_for(self, dt: datetime):
        """Extract feature vector from a datetime object."""
        return np.array([[
            dt.hour,
            dt.weekday(),       # 0=Monday
            dt.minute // 10     # 10-minute bucket
        ]])

    def predict_next_hour(self):
        """
        Predict occupancy probability for the next whole hour.

        Returns
        -------
        dict with keys:
          'probability'  : float 0-1
          'will_be_used' : bool
          'next_hour'    : str  e.g. "14:00"
          'confidence'   : str  "High" / "Medium" / "Low"
        """
        now = datetime.now()
        # Round up to the next full hour
        next_hour = now.replace(minute=0, second=0, microsecond=0)
        if now.minute > 0 or now.second > 0:
            from datetime import timedelta
            next_hour = next_hour + timedelta(hours=1)

        feat = self._features_for(next_hour)
        feat_scaled = self._scaler.transform(feat)

        proba = self._model.predict_proba(feat_scaled)[0]
        # Index 1 = probability of class "occupied"
        occupied_prob = float(proba[1]) if len(proba) > 1 else 0.5

        if occupied_prob >= 0.70:
            confidence = "High"
        elif occupied_prob >= 0.45:
            confidence = "Medium"
        else:
            confidence = "Low"

        result = {
            "probability": round(occupied_prob, 2),
            "will_be_used": bool(occupied_prob >= 0.50),
            "next_hour": next_hour.strftime("%H:%M"),
            "confidence": confidence
        }

        log_event(
            f"[AI] Occupancy prediction for {result['next_hour']}: "
            f"{int(occupied_prob * 100)}% ({confidence} confidence)"
        )
        return result

    def get_daily_forecast(self):
        """
        Return hour-by-hour occupancy probability for the rest of today.

        Returns list of dicts: [{'hour': '09:00', 'probability': 0.82}, ...]
        """
        now = datetime.now()
        forecast = []
        for h in range(now.hour + 1, 24):
            dt = now.replace(hour=h, minute=0, second=0, microsecond=0)
            feat = self._scaler.transform(self._features_for(dt))
            proba = self._model.predict_proba(feat)[0]
            occupied_prob = float(proba[1]) if len(proba) > 1 else 0.5
            forecast.append({
                "hour": int(h),
                "label": dt.strftime("%H:00"),
                "probability": round(float(occupied_prob), 2),
                "will_be_used": bool(occupied_prob >= 0.50)
            })
        return forecast


# ---------------------------------------------------------------------------
# AnomalyDetector  — Isolation Forest
# ---------------------------------------------------------------------------
class AnomalyDetector:
    """
    Detects unusual environmental sensor readings using an Isolation Forest.

    Normal baseline is learned from the first N readings collected at runtime,
    then the model flags deviations as potential faults or unauthorised use.

    ENHANCEMENT — Novel element:
      Adds a second layer of fault detection beyond the simple temperature
      threshold already in room_app.py — catches multi-sensor anomalies
      (e.g. temp+humidity both spiking) that a single threshold would miss.
    """

    # Collect this many readings before the model is ready
    WARMUP_SAMPLES = 30

    def __init__(self):
        self._model = IsolationForest(
            n_estimators=100,
            contamination=0.05,   # expect ~5% anomalies
            random_state=42
        )
        self._buffer = []         # stores (temp, humidity, pressure) tuples
        self._trained = False
        self._anomaly_score = 0.0

        # Pre-seed with typical classroom readings so the model works
        # immediately without waiting for 30 real samples
        self._preseed()

    def _preseed(self):
        """Seed buffer with plausible baseline readings."""
        np.random.seed(0)
        for _ in range(self.WARMUP_SAMPLES):
            temp = np.random.normal(22.0, 1.5)
            humi = np.random.normal(55.0, 5.0)
            pres = np.random.normal(1013.0, 2.0)
            self._buffer.append([temp, humi, pres])
        self._fit()

    def _fit(self):
        """Fit the Isolation Forest on the current buffer."""
        X = np.array(self._buffer)
        self._model.fit(X)
        self._trained = True

    def update(self, temperature: float, humidity: float, pressure: float):
        """
        Feed a new sensor reading into the detector.

        Returns
        -------
        dict with keys:
          'is_anomaly' : bool
          'score'      : float (0-1, higher = more anomalous)
          'message'    : str
        """
        sample = [temperature, humidity, pressure]
        self._buffer.append(sample)

        # Re-fit every 20 new readings to adapt to gradual drift
        if len(self._buffer) % 20 == 0:
            # Keep only the last 200 readings to avoid memory growth
            self._buffer = self._buffer[-200:]
            self._fit()

        if not self._trained:
            return {"is_anomaly": False, "score": 0.0, "message": "Warming up..."}

        x = np.array([sample])
        # decision_function returns negative scores for anomalies
        raw_score = self._model.decision_function(x)[0]
        prediction = self._model.predict(x)[0]   # -1 = anomaly, 1 = normal

        # Normalise to 0-1 range (higher = more anomalous)
        # Typical range of decision_function is roughly -0.5 to 0.5
        norm_score = round(float(np.clip((0.5 - raw_score) / 1.0, 0.0, 1.0)), 2)
        self._anomaly_score = norm_score

        is_anomaly = bool(prediction == -1)

        if is_anomaly:
            message = (
                f"Anomaly detected — Temp:{temperature}°C "
                f"Humi:{humidity}% Pres:{pressure}hPa"
            )
            log_event(f"[AI] {message}")
        else:
            message = "Normal"

        return {
            "is_anomaly": is_anomaly,
            "score": norm_score,
            "message": message
        }

    @property
    def anomaly_score(self):
        return self._anomaly_score
