"""
Core Data Processing Functions for FDSE Challenge

CANDIDATE TASK: Implement the three functions below according to their specifications.

These functions form the core of an industrial data processing pipeline.
You will work with real-world challenges like missing data, connection failures,
and noisy sensor readings.

IMPORTANT NOTES:
- Function signatures (names, parameters, return types) must not be changed
- You may add helper functions in this file or create new modules
- Focus on robustness, error handling, and data quality
- Document your assumptions and trade-offs in NOTES.md
- Aim for production-quality code, not just passing tests
"""

from typing import Dict, List, Optional, Tuple
import pandas as pd
import numpy as np


def ingest_data(
    data_batches: List[pd.DataFrame],
    validate: bool = True,
) -> pd.DataFrame:
    """
    Ingest and consolidate multiple batches of industrial sensor data.
    
    This function must handle real-world data quality issues:
    - Missing or null values
    - Duplicate readings
    - Out-of-order timestamps
    - Data from different sensors with different units
    - Potentially empty batches
    
    Args:
        data_batches: List of DataFrames, each with columns:
            - timestamp (datetime): When the reading was taken
            - sensor (str): Sensor identifier (e.g., "temperature", "pressure")
            - value (float): Sensor reading (may be NaN)
            - unit (str): Unit of measurement
            - quality (str): Data quality flag ("GOOD", "BAD", "UNCERTAIN")
        validate: If True, perform data validation and cleanup
    
    Returns:
        Consolidated DataFrame with cleaned, deduplicated, and sorted data.
        Should maintain all original columns plus any derived quality metrics.
    
    Raises:
        ValueError: If data_batches is empty or contains invalid data structures
    
    Example:
        >>> batches = simulator.get_batch_readings(num_batches=5)
        >>> clean_data = ingest_data(batches, validate=True)
        >>> print(f"Ingested {len(clean_data)} readings from {len(batches)} batches")
    
    CANDIDATE TODO:
    - Implement robust data ingestion
    - Handle edge cases (empty batches, all bad quality, etc.)
    - Remove duplicates intelligently
    - Sort by timestamp
    - Consider filtering by quality flags
    - Document your data cleaning strategy in NOTES.md
    """
    # ---- Validation and Cleaning ---- 
    if validate:
        # ---- Basic validation on input container ----
        if not isinstance(data_batches, list):
            raise ValueError("data_batches must be a list of pandas DataFrames")
        if len(data_batches) == 0:
            raise ValueError("data_batches is empty")
        
        REQUIRED_COLUMNS = {"timestamp", "sensor", "value", "unit", "quality"}
        QUALITY_ORDER = {"BAD": 0, "UNCERTAIN": 1, "GOOD": 2}

        cleaned_batches = []

        for i, batch in enumerate(data_batches):
            # Skip None or non-DataFrame with explicit error
            if batch is None:
                continue
            if not isinstance(batch, pd.DataFrame):
                raise ValueError(f"Batch {i} is not a pandas DataFrame")

            # Skip completely empty frames
            if batch.empty:
                continue

            missing = REQUIRED_COLUMNS - set(batch.columns)
            if missing:
                raise ValueError(
                    f"Batch {i} is missing required columns: {', '.join(sorted(missing))}"
                )

            df = batch.copy()

        
            # 1) Ensure timestamp is datetime and drop invalid/null
            df["timestamp"] = pd.to_datetime(df["timestamp"], errors="coerce")
            df = df.dropna(subset=["timestamp"])

            # 2) Basic sanity on sensor and unit: drop rows with missing identifiers
            df = df.dropna(subset=["sensor", "unit"])

            # 3) Normalize and score quality flags
            df["quality"] = (
                df["quality"]
                .astype(str)
                .str.upper()
                .str.strip()
            )

            # Map to numeric quality score
            df["quality_score"] = df["quality"].map(QUALITY_ORDER)

            # Unknown flags → UNCERTAIN by default
            mask_unknown = df["quality_score"].isna()
            if mask_unknown.any():
                df.loc[mask_unknown, "quality"] = "UNCERTAIN"
                df.loc[mask_unknown, "quality_score"] = QUALITY_ORDER["UNCERTAIN"]

            # 4) Coerce value to numeric; keep NaNs but they’ll be explicit
            df["value"] = pd.to_numeric(df["value"], errors="coerce")

            cleaned_batches.append(df)

        # If everything was None/empty after cleaning, return an empty but well-formed frame
        if not cleaned_batches:
            cols = list(REQUIRED_COLUMNS) + ["quality_score"]
            return pd.DataFrame(columns=cols)

        # ---- Concatenate all batches ----
        data = pd.concat(cleaned_batches, ignore_index=True)


        # Remove exact duplicate rows first
        data = data.drop_duplicates()

        # Intelligent de-duplication: same (timestamp, sensor) → keep the best-quality row
        # If multiple with same quality_score, keep the last (often latest batch).
        if "quality_score" in data.columns:
            data = (
                data
                .sort_values(["timestamp", "sensor", "quality_score"])
                .drop_duplicates(subset=["timestamp", "sensor"], keep="last")
            )

        # Final global sort by timestamp to handle out-of-order ingestion
        data = data.sort_values("timestamp").reset_index(drop=True)

    else:
        # Simple concatenation without validation
        data = pd.concat(data_batches, ignore_index=True)

    return data






def detect_anomalies(
    data: pd.DataFrame,
    sensor_name: str,
    method: str = "zscore",
    threshold: float = 3.0,
) -> pd.DataFrame:
    """
    Detect anomalies in sensor data using statistical methods.
    
    Industrial sensors can produce anomalous readings due to:
    - Equipment malfunctions
    - Environmental changes
    - Sensor calibration drift
    - Communication errors
    
    Args:
        data: DataFrame from ingest_data() containing sensor readings
        sensor_name: Name of the sensor to analyze (e.g., "temperature")
        method: Detection method - "zscore", "iqr", or "rolling"
            - "zscore": Flag values beyond threshold standard deviations from mean
            - "iqr": Flag values beyond threshold * IQR from quartiles
            - "rolling": Flag based on rolling window statistics
        threshold: Sensitivity parameter (interpretation depends on method)
    
    Returns:
        DataFrame with original data plus new columns:
            - is_anomaly (bool): True if reading is anomalous
            - anomaly_score (float): Numeric score indicating severity
            - detection_method (str): Method used for detection
    
    Raises:
        ValueError: If sensor_name not found or method not supported
        ValueError: If insufficient data for the chosen method
    
    Example:
        >>> anomalies = detect_anomalies(clean_data, "temperature", method="zscore", threshold=3.0)
        >>> num_anomalies = anomalies['is_anomaly'].sum()
        >>> print(f"Found {num_anomalies} anomalies in temperature data")
    
    CANDIDATE TODO:
    - Implement at least the "zscore" method (others are optional but valued)
    - Handle missing values appropriately
    - Consider data quality flags in anomaly detection
    - Return meaningful anomaly scores for ranking/prioritization
    - Think about edge cases: what if all data is anomalous? None is?
    - Document your approach and limitations in NOTES.md
    """
    if not isinstance(data, pd.DataFrame):
        raise ValueError("data must be a pandas DataFrame")
    if "sensor" not in data.columns or "value" not in data.columns:
        raise ValueError("data must contain at least 'sensor' and 'value' columns")

    method = method.lower()
    supported_methods = {"zscore", "iqr", "rolling"}
    if method not in supported_methods:
        raise ValueError(f"Unsupported method '{method}'. "
                         f"Supported: {', '.join(sorted(supported_methods))}")

    # Filter to the sensor of interest
    df = data.copy()
    df = df[df["sensor"] == sensor_name].copy()
    if df.empty:
        raise ValueError(f"No data found for sensor '{sensor_name}'")

    # Sort by timestamp if present (important for rolling)
    if "timestamp" in df.columns:
        df = df.sort_values("timestamp")

    # Initialize output columns
    df["is_anomaly"] = False
    df["anomaly_score"] = np.nan
    df["detection_method"] = method

    # Work only on rows with non-missing values
    valid_mask = df["value"].notna()
    valid = df[valid_mask]

    if len(valid) < 2:
        raise ValueError("Insufficient non-missing data points for anomaly detection")

    # Helper: apply quality weighting (optional, mild effect)
    # GOOD -> 1.0, UNCERTAIN -> 1.1, BAD -> 1.25
    quality_factor = pd.Series(1.0, index=df.index)
    if "quality" in df.columns:
        q = df["quality"].astype(str).str.upper().str.strip()
        factor_map = {"GOOD": 1.0, "UNCERTAIN": 1.1, "BAD": 1.25}
        quality_factor = q.map(factor_map).fillna(1.1)  # unknown -> treat as UNCERTAIN

    # --- Method implementations ---

    if method == "zscore":
        mean = valid["value"].mean()
        std = valid["value"].std(ddof=0)
        if std == 0 or np.isnan(std):
            raise ValueError("Standard deviation is zero; cannot use z-score method")

        z = (valid["value"] - mean) / std
        score = z.abs()

        # Apply quality weighting
        score = score * quality_factor.loc[valid.index]

        anomalies = score >= threshold

        df.loc[valid.index, "anomaly_score"] = score
        df.loc[valid.index, "is_anomaly"] = anomalies

    elif method == "iqr":
        q1 = valid["value"].quantile(0.25)
        q3 = valid["value"].quantile(0.75)
        iqr = q3 - q1
        if iqr == 0 or np.isnan(iqr):
            raise ValueError("IQR is zero; cannot use IQR-based method")

        lower = q1 - threshold * iqr
        upper = q3 + threshold * iqr

        val = valid["value"]
        below = val < lower
        above = val > upper

        # Distance outside the band, normalized by IQR
        distance = np.where(
            below,
            (lower - val),
            np.where(above, (val - upper), 0.0)
        )
        score = np.abs(distance) / (iqr + 1e-12)

        score = score * quality_factor.loc[valid.index]
        anomalies = (below | above)

        df.loc[valid.index, "anomaly_score"] = score
        df.loc[valid.index, "is_anomaly"] = anomalies

    elif method == "rolling":
        # Rolling z-score based on window statistics
        # Fixed window; could be parameterized if needed
        window = 25
        min_periods = max(10, int(window / 2))

        if len(valid) < min_periods:
            raise ValueError(
                f"Insufficient data for rolling method "
                f"(need at least {min_periods} points)"
            )

        # Use the valid-only series but aligned to df index
        roll_mean = valid["value"].rolling(window=window, min_periods=min_periods).mean()
        roll_std = valid["value"].rolling(window=window, min_periods=min_periods).std(ddof=0)

        # Avoid division by zero
        roll_std = roll_std.replace(0, np.nan)

        rolling_z = (valid["value"] - roll_mean) / roll_std
        score = rolling_z.abs()

        # Apply quality weighting
        score = score * quality_factor.loc[valid.index]

        anomalies = score >= threshold

        df.loc[valid.index, "anomaly_score"] = score
        df.loc[valid.index, "is_anomaly"] = anomalies.fillna(False)

    # Ensure boolean type for is_anomaly
    df["is_anomaly"] = df["is_anomaly"].astype(bool)

    return df


def summarize_metrics(
    data: pd.DataFrame,
    group_by: Optional[str] = "sensor",
    time_window: Optional[str] = None,
) -> Dict[str, Dict[str, float]]:
    """
    Generate summary statistics for industrial sensor data.
    
    Summaries help operators and engineers understand system behavior:
    - Overall sensor performance
    - Data quality metrics
    - Temporal patterns
    - Anomaly rates
    
    Args:
        data: DataFrame from ingest_data() or detect_anomalies()
        group_by: Column to group by (typically "sensor")
        time_window: Optional pandas frequency string for time-based aggregation
            Examples: "1h" (hourly), "15min" (15 minutes), "1d" (daily)
            If None, compute overall statistics without time grouping
    
    Returns:
        Nested dictionary structure:
        {
            "sensor_name": {
                "mean": float,
                "std": float,
                "min": float,
                "max": float,
                "count": int,
                "null_count": int,
                "good_quality_pct": float,
                "anomaly_rate": float,  # if anomaly data available
                # ... additional metrics as appropriate
            },
            ...
        }
        
        If time_window is specified, returns time-indexed groups.
    
    Raises:
        ValueError: If group_by column doesn't exist
        ValueError: If data is empty or invalid
    
    Example:
        >>> metrics = summarize_metrics(anomaly_data, group_by="sensor")
        >>> temp_metrics = metrics["temperature"]
        >>> print(f"Temperature: {temp_metrics['mean']:.1f}°C ± {temp_metrics['std']:.1f}")
        >>> print(f"Data quality: {temp_metrics['good_quality_pct']:.1f}% good readings")
    
    CANDIDATE TODO:
    - Compute essential statistics (mean, std, min, max, count)
    - Calculate data quality metrics (null rate, quality flag distribution)
    - If anomaly detection was run, include anomaly statistics
    - Handle time-based grouping if time_window is provided
    - Consider what metrics are most valuable for industrial monitoring
    - Ensure robust handling of edge cases (all nulls, single value, etc.)
    - Document your metric choices in NOTES.md
    """
        # ---- Basic validation ----
    if not isinstance(data, pd.DataFrame):
        raise ValueError("data must be a pandas DataFrame")
    if data.empty:
        raise ValueError("data is empty")
    if "value" not in data.columns:
        raise ValueError("data must contain a 'value' column")
    if group_by is not None and group_by not in data.columns:
        raise ValueError(f"group_by column '{group_by}' not found in data")

    # Helper to compute metrics for a single DataFrame group
    def _compute_group_metrics(df_group: pd.DataFrame) -> Dict[str, float]:
        metrics: Dict[str, float] = {}

        values = df_group["value"]
        non_null = values.dropna()

        # Core stats (NaN if no valid values)
        metrics["mean"] = float(non_null.mean()) if not non_null.empty else float("nan")
        metrics["std"] = float(non_null.std(ddof=0)) if not non_null.empty else float("nan")
        metrics["min"] = float(non_null.min()) if not non_null.empty else float("nan")
        metrics["max"] = float(non_null.max()) if not non_null.empty else float("nan")

        # Counts
        count = len(df_group)
        null_count = int(values.isna().sum())
        valid_count = count - null_count

        metrics["count"] = int(count)
        metrics["null_count"] = int(null_count)
        metrics["valid_count"] = int(valid_count)
        metrics["null_pct"] = float(null_count / count * 100.0) if count > 0 else float("nan")

        # Data quality metrics
        if "quality" in df_group.columns and count > 0:
            q = df_group["quality"].astype(str).str.upper().str.strip()
            good = (q == "GOOD").sum()
            metrics["good_quality_pct"] = float(good / count * 100.0)
        else:
            metrics["good_quality_pct"] = float("nan")

        # Anomaly metrics (if available)
        if "is_anomaly" in df_group.columns and count > 0:
            anomalies = df_group["is_anomaly"] == True
            metrics["anomaly_rate"] = float(anomalies.sum() / count * 100.0)
        else:
            metrics["anomaly_rate"] = float("nan")

        return metrics

    # ---- No time-window: simple grouping ----
    if time_window is None:
        result: Dict[str, Dict[str, float]] = {}

        if group_by is None:
            # Single overall group
            result["__all__"] = _compute_group_metrics(data)
        else:
            for key, df_group in data.groupby(group_by):
                result[str(key)] = _compute_group_metrics(df_group)

        return result

    # ---- Time-window-based grouping ----
    # Require timestamp for resampling
    if "timestamp" not in data.columns:
        raise ValueError("time_window was provided but 'timestamp' column is missing")

    df_ts = data.copy()
    df_ts["timestamp"] = pd.to_datetime(df_ts["timestamp"], errors="coerce")
    df_ts = df_ts.dropna(subset=["timestamp"])
    if df_ts.empty:
        raise ValueError("No valid timestamps available for time-based aggregation")

    df_ts = df_ts.set_index("timestamp")

    result: Dict[str, Dict[str, Dict[str, float]]] = {}

    if group_by is None:
        # Only time-based groups, single logical group
        result["__all__"] = {}
        for ts, df_window in df_ts.resample(time_window):
            if df_window.empty:
                continue
            time_key = ts.isoformat()
            result["__all__"][time_key] = _compute_group_metrics(df_window)
    else:
        # Group by sensor (or group_by) then resample within each group
        for group_value, df_group in df_ts.groupby(group_by):
            group_key = str(group_value)
            result[group_key] = {}
            # resample per group
            for ts, df_window in df_group.resample(time_window):
                if df_window.empty:
                    continue
                time_key = ts.isoformat()
                result[group_key][time_key] = _compute_group_metrics(df_window)

    return result


