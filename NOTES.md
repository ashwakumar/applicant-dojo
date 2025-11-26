# Implementation Notes

**Candidate Name:** Ashwani Kumar  
**Date:** 26.11.2025
**Time Spent:** 2 hours

---

## 📝 Summary

I implemented a modular and production-oriented pipeline for processing industrial sensor data, focusing on robust ingestion, quality-aware anomaly detection, and comprehensive metric summarization.

**Key Components Built**
1. ingest_data()
  - Consolidates multiple sensor data batches.
  - Handles real-world data issues such as missing values, duplicates, timestamp ordering, and data quality flags.
  - Implements intelligent deduplication using (timestamp, sensor) while preserving the best-quality record.
  - Produces a clean, sorted dataset ready for analysis.

2. detect_anomalies()
  - Implements three anomaly detection methods: Z-Score, IQR, and Rolling Window.
  - Supports noisy and non-stationary sensor signals.
  - Incorporates sensor quality flags into anomaly scoring for more realistic prioritization.

3. summarize_metrics()
  - Generates descriptive statistics, data quality metrics, and anomaly rates.
  - Supports grouping by sensor or time window (e.g., hourly, daily) via resampling.
  - Enables both global and time-based performance analysis for operational insights.
  
---

## ✅ Completed

List what you successfully implemented:

- [✅] `ingest_data()` - basic functionality
- [✅] `ingest_data()` - deduplication
- [✅] `ingest_data()` - sorting
- [✅] `ingest_data()` - validation
- [✅] `detect_anomalies()` - zscore method
- [✅] `detect_anomalies()` - additional methods (iqr/rolling)
- [✅] `summarize_metrics()` - basic statistics
- [✅] `summarize_metrics()` - quality metrics
- [✅] `summarize_metrics()` - time windowing
- [❌] Additional tests beyond exposed tests

---

## 🤔 Assumptions & Design Decisions

Document key assumptions and why you made certain design choices.

### Data Ingestion
- **Assumption 1:** Assumed that logical duplicates should be identified by (timestamp, sensor) rather than full row equality.
  - **Rationale:** Two readings at the same moment from the same sensor represent the same measurement event, even if value or unit slightly differ due to transmission noise or unit conversion differences.
  - **Alternative considered:** Matching duplicates using (timestamp, sensor, value) but this could miss cases where values slightly differ due to rounding or calibration.

- **Assumption 2:** Chose to keep rows with BAD quality but flag them rather than dropping immediately.
  - **Rationale:** Even poor-quality readings may be useful for diagnostics, anomaly detection, or downstream quality checks.
  - **Alternative consideration** Completely filtering out BAD readings during ingestion; decided against it to maintain flexibility. Can be fully removed by introducing some more flags.

- **Assumption 3:** Unknown quality flags (e.g., "OK", "LOW", missing) are mapped to UNCERTAIN instead of being discarded.
  - **Rationale:** Prevents unnecessary data loss while still marking them as less trustworthy.
  - **Alternative considered:** Reject unknown flags and raise errors, which could interrupt ingestion workflows.

  - **Assumption 4:** value is coerced to numeric, allowing NaN values to remain.
  - **Rationale:** Invalid numeric readings should not break ingestion; downstream logic (e.g., imputation) can choose how to address them.
  - **Alternative considered:** Drop rows where value is not numeric; but this might discard too much useful context.


### Anomaly Detection
- **Method choice:** Implemented three methods: Z-Score, IQR, and Rolling Window.
    - Z-Score is effective for normally distributed and stable sensor signals.
    - IQR is robust to outliers and skewed distributions, making it suitable for industrial data with heavy tails or sudden spikes.
    - Rolling Window is ideal for time-dependent and non-stationary sensor data where behavior changes gradually (e.g., temperature drift, pressure buildup).
    - Providing multiple methods allows flexibility depending on sensor characteristics and use-case requirements.
- **Threshold handling:** Threshold values act as sensitivity levels and are interpreted differently per method:
    - In Z-Score, the threshold represents how many standard deviations away from the mean a reading is considered anomalous.
    - In IQR, the threshold scales the interquartile range to define upper and lower allowable limits.
    - In Rolling, the threshold applies to z-scores computed on a sliding statistical window.
    Edge cases:
    - If std deviation or IQR is zero, the method raises an error because statistical dispersion is insufficient to detect anomalies.
    - If too few data points are available (especially in rolling), the function raises a ValueError to avoid unreliable results.
- **Missing data:** NaN values in the value column are not used in statistical calculations (excluded using notna()).
    - Rows with NaN values remain in the output but receive:
        - anomaly_score = NaN
        - is_anomaly = False
    - Missing or unknown quality flags are treated as UNCERTAIN, but not automatically marked as anomalies.

### Metrics Summarization
- **Metric selection:** Chose core descriptive statistics (mean, std, min, max) to capture central tendency and spread, along with count, valid_count, and null_count/null_pct to quantify data availability and missingness. Added good_quality_pct (based on quality flags) and anomaly_rate (if anomaly detection was run) to give operators a quick view of signal reliability and abnormal behavior.
- **Aggregation strategy:** Metrics are computed per logical group (typically by sensor) using pandas groupby, with an optional time-based aggregation using resample on the timestamp index. Without a time_window, summaries describe overall behavior per group; with time_window, metrics are calculated for each group within each time bucket (e.g., per sensor per hour), enabling temporal trend analysis.

---

## ⚠️ Known Limitations

- Unit normalization was not implemented
- Sparse or irregular time-series data handling not implemented for rolling method
- What if all data is BAD/UNCERTAIN, then auto detection is not implemented. 


### Edge Cases Not Fully Handled
1. **[Edge case 1]:** All values for a sensor are NaN
   - **Impact:** Statistical calculations (mean, std, min, max) return NaN. Anomaly detection may fail for z-score or rolling methods due to zero variance.
   - **Workaround:** Currently returns NaN gracefully, but could provide explicit messaging or skip those sensors entirely.

2. **[Edge case 2]:** Zero variance signals (constant sensor readings)
   - **Impact:** z-score and rolling methods raise errors due to zero standard deviation, preventing anomaly detection for those sensors.
   - **Workaround:** Could automatically switch to IQR or rule-based anomaly detection for flat signals.

3. **[Edge case 3]:** Missing or inconsistent unit information
   - **Impact:** Cannot detect or correct unit mismatches, which may distort comparisons across batches.
   - **Workaround:** Could add a unit normalization layer once sensor metadata is available.

4. **[Edge case 4]:** Rolling method sensitivity to sparse or irregular timestamps
   - **Impact:**Resampling may misrepresent temporal patterns if data frequency varies widely.
   - **Workaround:** Could implement adaptive window sizing or interpolate missing timestamps.

### Performance Considerations
- **Large datasets:** GroupBy and resampling operations scale reasonably well for moderate datasets (10k–100k rows), but may slow down with millions of records. Rolling window operations have O(n) complexity and may become bottlenecks.
- **Memory usage:** Keeping multiple DataFrame copies (during filtering, grouping, or timestamp conversion) may increase memory footprint, especially for time-window analysis.
- **Possible improvement:** Use chunked processing, lazy evaluation (e.g., Dask), or streaming for massive real-time sensor data.
---

## 🚀 Next Steps

### Priority 1: Implement unit normalization and conversion
- **What:** Automatically detect and convert different units (e.g., Celsius to Fahrenheit, kPa to Pa) to a standard format.
- **Why:** Ensures consistency for downstream analytics and prevents incorrect comparisons.
- **Estimated effort:** 30 min , if I know the list of all sensors (Although, temperature and Pressure is mentioned but there might be another sensors as well so couldnot attempt this now)


### Priority 2: Add timezone normalization
- **What:** Ensure timestamps from different batches are converted to a consistent timezone.
- **Why:** Prevents temporal misalignment of readings across sources.
- **Estimated effort:** 30 min

### Priority 3: Add detailed data validation and reporting
- **What:** Include a validation report showing number of dropped rows, duplicate counts, quality flag distribution, and missing values.
- **Why:** Improves transparency and helps understand data quality.
- **Estimated effort:** 1 hours

### Priority 4: Enhance anomaly detection methods
- **What:** Extend detect_anomalies() with additional methods (e.g., configurable rolling window size, seasonal baselines, or model-based approaches like isolation forests), and expose method-specific parameters.
- **Why:** Different sensors and production regimes may require different anomaly detection strategies; richer methods improve detection accuracy and reduce false positives/negatives.
- **Estimated effort:** depending on how many methods and parameters are added

### Additional Features
- Introduce configurable quality filtering (Allow users to define rules like drop BAD, keep only GOOD, or impute UNCERTAIN. which can increases flexibility for different stakeholders (analysts, engineers, ML teams).)
- Implement real-time data ingestion and anomaly streaming using incremental updates, enabling live monitoring and alert generation.

### Testing & Validation
- Unit tests for each method (z-score, IQR, rolling) using controlled synthetic datasets.
- Tests for edge cases: all-NaN data, zero variance signals, missing timestamp, inconsistent units, and small datasets (<2 rows).
- Tests to verify quality weighting logic in anomaly detection.
- Time-window grouping tests to ensure correct resampling per sensor.
- Validation to warn if more than a certain percentage of data is flagged anomalous (possible sensor failure).
- Timestamp continuity validation to detect large gaps or duplicate timestamps.
- Unit consistency checks (detect sensors reporting in multiple incompatible units).

---

## ❓ Questions for the Team

1. **[Question about requirements]:** In production, should sensors with consistently BAD data quality be auto-suppressed, flagged for maintenance, or still included in analytics?
2. **[Question about design]:** Would you prefer a more conservative duplicate handling approach (keep earliest/best record) or allow domain rules (e.g., prioritizing newer calibration data).
3. **[Technical question]:** Are there any ML based specific anomaly detection techniques you currently use?

---

## 💡 Interesting Challenges

What did you find most interesting or challenging about this exercise?

- **Most challenging:** Designing the ingestion pipeline to handle real-world data issues like missing timestamps, inconsistent quality flags, and duplicate readings intelligently; not just dropping data, but preserving what’s meaningful. Ensuring robust deduplication using (timestamp, sensor) while keeping the best-quality record required careful thought. Also, making anomaly detection methods handle sparse, noisy, and low-quality data without crashing (e.g., zero variance, NaN-heavy data) was challenging.
- **Most interesting:** I enjoyed thinking about how data quality and anomaly detection interact, not just detecting anomalies statistically, but making anomaly scores sensitive to quality flags (GOOD, UNCERTAIN, BAD). Also, adding quality-aware scoring and integrating anomaly rates into the final performance metrics made the processing pipeline feel more “industrial-grade” rather than just numeric.
- **Learned:** I explored how rolling window anomaly detection behaves with uneven timestamps and realized the importance of resampling and indexing by time before using rolling statistics. Also, I researched realistic approaches for handling sensor data ingestion (e.g., retention of BAD data for diagnostics, not just cleaning). It gave me deeper insight into how industrial monitoring systems balance data accuracy, traceability, and interpretability, not just statistical correctness. TBH, This was preaty new to me. (before that I handled the data by just removing the bad data mostly in ML)

---

## 🔧 Development Environment

Document your setup for reproducibility.

- **Python version:** 3.13.9
- **OS:** Windows 11
- **Editor/IDE:** VS Code
- **Additional tools:** Some Extension in VS code for reformatting, and arranging

---

## 📚 References

Any resources you consulted (documentation, articles, etc.).

- Wikipedia for method formulas
- AI tool (Chatgpt) for reformulating the codes and to get some more fail case of the methods (in which case code should give error warnings etc )
---

## 💭 Final Thoughts

Any additional context you want reviewers to know.

I really enjoyed working on this task and would love to take on more challenges like this. Sometimes it's not so much about writing the code, but the thought process behind the approach, and I truly appreciated that aspect here.

---

**Thank you for the opportunity!** I look forward to discussing this implementation.
