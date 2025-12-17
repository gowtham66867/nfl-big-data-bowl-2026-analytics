# Ball-in-Air Response Index (BARI)

## NFL Big Data Bowl 2026 - Analytics Competition

### Overview

This project introduces the **Ball-in-Air Response Index (BARI)**, a novel metric that quantifies how effectively players pursue the ball during the critical window after the pass is thrown. Using the known ball landing location and post-pass tracking data, BARI measures pursuit quality for both receivers and defenders.

### Metric Components

BARI captures three key aspects of player movement:

1. **Pursuit Efficiency (PE)** - 40% weight
   - How directly a player moves toward the ball landing spot
   - Formula: `optimal_distance / actual_distance_traveled`
   - Range: 0-1 (1.0 = perfect straight-line pursuit)

2. **Closing Rate (CR)** - 35% weight
   - How much distance was closed to ball landing spot
   - Formula: `(initial_distance - final_distance) / initial_distance`
   - Range: 0-1+ (higher = better)

3. **Speed Efficiency (SE)** - 25% weight
   - Average speed relative to typical maximum
   - Formula: `avg_speed / max_typical_speed`

### Final Score

```python
BARI = 0.40 × PE × 100 + 0.35 × CR × 100 + 0.25 × SE × 100
```

Scale: 0-100 (higher = better pursuit)

### Repository Structure

```text
NFL Big Data Bowl 2026 - Analytics/
├── nfl_bdb_2026_analysis.ipynb  # Main analysis notebook
├── requirements.txt              # Python dependencies
├── README.md                     # This file
└── data/
    └── train/
        ├── input_2023_w[01-18].csv   # Pre-pass tracking
        ├── output_2023_w[01-18].csv  # Post-pass tracking (ball-in-air)
    └── supplementary_data.csv        # Game/play context
```

### Setup Instructions

1. **Install Dependencies**
   ```bash
   pip install -r requirements.txt
   ```

2. **Configure Kaggle API**
   - Place `kaggle.json` in `~/.kaggle/`
   - Or run directly on Kaggle

3. **Download Data**
   ```bash
   kaggle competitions download -c nfl-big-data-bowl-2026-analytics -p ./data/
   unzip ./data/nfl-big-data-bowl-2026-analytics.zip -d ./data/
   ```

4. **Run Notebook**
   - Open `nfl_bdb_2026_analysis.ipynb` in Jupyter
   - Execute all cells

### Key Findings

- **Higher BARI correlates with catch success** - Receivers with BARI >70 have significantly higher catch rates
- **Position-specific patterns** - Cornerbacks show different pursuit profiles than safeties/linebackers
- **Closing rate is predictive** - Players who close more distance make more plays on the ball

### Applications

| Stakeholder | Application |
|-------------|-------------|
| Coaches | Evaluate route efficiency and pursuit angles |
| Scouts | Identify players who excel at tracking the ball |
| Analysts | Compare player/team pursuit strategies |
| Broadcast | Real-time pursuit efficiency overlays |

### Data Sources

| File | Description |
|------|-------------|
| `input_2023_w*.csv` | Pre-pass tracking with `ball_land_x`, `ball_land_y` |
| `output_2023_w*.csv` | Post-pass (ball-in-air) tracking positions |
| `supplementary_data.csv` | Game/play context, pass results, coverage types |

### Key Variables

- `player_role`: Targeted Receiver, Defensive Coverage, Passer, Other Route Runner
- `ball_land_x/y`: Known ball landing location (crucial for BARI!)
- `pass_result`: C (Complete), I (Incomplete), IN (Interception)

### Competition Track

**University Track** - Open to college and graduate students

---

*NFL Big Data Bowl 2026 - Powered by AWS*
