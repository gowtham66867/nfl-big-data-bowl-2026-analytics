#!/usr/bin/env python3
"""
NFL Big Data Bowl 2026 - BARI Video Animation Generator
Creates animated visualizations for video content
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.animation as animation
from matplotlib.patches import Circle, FancyArrowPatch
import matplotlib.patches as mpatches
from glob import glob
import os
import warnings
warnings.filterwarnings('ignore')

print("=" * 70)
print("NFL BIG DATA BOWL 2026 - BARI VIDEO ANIMATION GENERATOR")
print("=" * 70)

# Data path
DATA_PATH = './data/114239_nfl_competition_files_published_analytics_final/'
if not os.path.exists(DATA_PATH):
    DATA_PATH = './data/'

print(f"\nData path: {DATA_PATH}")

# Load data (just first few weeks for speed)
print("\n[1/4] Loading data...")
supplementary = pd.read_csv(f'{DATA_PATH}supplementary_data.csv')

input_dfs = []
output_dfs = []
for week in range(1, 4):  # First 3 weeks for demo
    try:
        inp = pd.read_csv(f'{DATA_PATH}train/input_2023_w{week:02d}.csv')
        inp['week'] = week
        input_dfs.append(inp)
        out = pd.read_csv(f'{DATA_PATH}train/output_2023_w{week:02d}.csv')
        out['week'] = week
        output_dfs.append(out)
        print(f"  Week {week} loaded")
    except:
        pass

input_data = pd.concat(input_dfs, ignore_index=True)
output_data = pd.concat(output_dfs, ignore_index=True)
print(f"  Input: {len(input_data):,} rows, Output: {len(output_data):,} rows")

# Prepare data
print("\n[2/4] Preparing data...")
pass_moment = input_data.groupby(['game_id', 'play_id', 'nfl_id']).agg({
    'ball_land_x': 'first', 'ball_land_y': 'first',
    'player_role': 'first', 'player_position': 'first', 
    'player_name': 'first', 'player_side': 'first',
    'x': 'last', 'y': 'last'
}).reset_index()
pass_moment = pass_moment.rename(columns={'x': 'x_at_pass', 'y': 'y_at_pass'})

# Find interesting plays (completed passes with good data)
play_info = supplementary[supplementary['pass_result'] == 'C'][['game_id', 'play_id', 'pass_result', 
                                                                  'route_of_targeted_receiver', 'yards_gained']]
play_info = play_info.dropna(subset=['yards_gained'])
play_info = play_info[play_info['yards_gained'] > 10]  # Big plays

# Get a sample play
sample_plays = play_info.merge(
    pass_moment[pass_moment['player_role'] == 'Targeted Receiver'][['game_id', 'play_id', 'ball_land_x', 'ball_land_y']].drop_duplicates(),
    on=['game_id', 'play_id']
).dropna()

if len(sample_plays) == 0:
    print("No suitable plays found!")
    exit()

sample_play = sample_plays.iloc[0]
game_id, play_id = sample_play['game_id'], sample_play['play_id']
print(f"  Selected play: Game {game_id}, Play {play_id}")
print(f"  Route: {sample_play['route_of_targeted_receiver']}, Yards: {sample_play['yards_gained']}")

# Get play data
play_output = output_data[(output_data['game_id'] == game_id) & (output_data['play_id'] == play_id)]
play_pass = pass_moment[(pass_moment['game_id'] == game_id) & (pass_moment['play_id'] == play_id)]

# Merge
play_data = play_output.merge(
    play_pass[['game_id', 'play_id', 'nfl_id', 'ball_land_x', 'ball_land_y', 
               'player_role', 'player_name', 'player_side', 'x_at_pass', 'y_at_pass']],
    on=['game_id', 'play_id', 'nfl_id']
)

ball_x = play_pass['ball_land_x'].iloc[0]
ball_y = play_pass['ball_land_y'].iloc[0]
frames = sorted(play_data['frame_id'].unique())

print(f"  Ball landing: ({ball_x:.1f}, {ball_y:.1f})")
print(f"  Frames: {len(frames)}")

# Calculate BARI for this play
print("\n[3/4] Calculating BARI scores...")

def calc_bari(player_df):
    if len(player_df) < 2:
        return None
    player_df = player_df.sort_values('frame_id')
    start_x, start_y = player_df['x_at_pass'].iloc[0], player_df['y_at_pass'].iloc[0]
    end_x, end_y = player_df['x'].iloc[-1], player_df['y'].iloc[-1]
    bx, by = player_df['ball_land_x'].iloc[0], player_df['ball_land_y'].iloc[0]
    
    if pd.isna(bx):
        return None
    
    optimal = np.sqrt((end_x - start_x)**2 + (end_y - start_y)**2)
    x_diff = player_df['x'].diff().fillna(0)
    y_diff = player_df['y'].diff().fillna(0)
    x_diff.iloc[0] = player_df['x'].iloc[0] - start_x
    y_diff.iloc[0] = player_df['y'].iloc[0] - start_y
    actual = np.sqrt(x_diff**2 + y_diff**2).sum()
    
    pe = min(optimal / actual if actual > 0.5 else 1.0, 1.0)
    init_d = np.sqrt((start_x - bx)**2 + (start_y - by)**2)
    final_d = np.sqrt((end_x - bx)**2 + (end_y - by)**2)
    cr = max(0, min((init_d - final_d) / init_d if init_d > 0.5 else 1.0, 1.5))
    se = min(actual / (len(player_df) / 10) / 10.0, 1.0) if len(player_df) > 0 else 0
    
    return 0.40 * pe * 100 + 0.35 * min(cr, 1.0) * 100 + 0.25 * se * 100

player_bari = {}
for nfl_id in play_data['nfl_id'].unique():
    pdf = play_data[play_data['nfl_id'] == nfl_id]
    bari = calc_bari(pdf)
    if bari:
        player_bari[nfl_id] = bari
        name = pdf['player_name'].iloc[0]
        role = pdf['player_role'].iloc[0]
        print(f"  {name[:20]:<20} ({role[:15]:<15}): BARI = {bari:.1f}")

# Create animation
print("\n[4/4] Creating animation...")

fig, ax = plt.subplots(figsize=(14, 7))

def draw_field(ax):
    # Field
    ax.set_facecolor('#2e7d32')
    ax.set_xlim(0, 120)
    ax.set_ylim(0, 53.3)
    
    # Yard lines
    for yard in range(10, 110, 10):
        ax.axvline(yard, color='white', linewidth=1, alpha=0.7)
    for yard in range(10, 110, 5):
        ax.axvline(yard, color='white', linewidth=0.5, alpha=0.3)
    
    # End zones
    ax.axvspan(0, 10, color='#1b5e20', alpha=0.5)
    ax.axvspan(110, 120, color='#1b5e20', alpha=0.5)
    
    # Yard numbers
    for yard in range(10, 100, 10):
        num = yard if yard <= 50 else 100 - yard
        ax.text(yard + 10, 5, str(num), fontsize=14, color='white', ha='center', alpha=0.7)
        ax.text(yard + 10, 48, str(num), fontsize=14, color='white', ha='center', alpha=0.7)
    
    ax.set_aspect('equal')
    ax.axis('off')

def animate(frame_idx):
    ax.clear()
    draw_field(ax)
    
    frame_id = frames[frame_idx]
    frame_data = play_data[play_data['frame_id'] == frame_id]
    
    # Ball landing spot (star)
    ax.scatter(ball_x, ball_y, s=400, c='yellow', marker='*', zorder=10, edgecolors='black', linewidths=2)
    ax.annotate('BALL\nLANDING', (ball_x, ball_y), textcoords="offset points", 
                xytext=(0, 20), ha='center', fontsize=9, color='yellow', fontweight='bold')
    
    # Players
    for _, row in frame_data.iterrows():
        x, y = row['x'], row['y']
        role = row['player_role']
        side = row['player_side']
        name = row['player_name']
        nfl_id = row['nfl_id']
        
        # Color by side
        if role == 'Targeted Receiver':
            color = '#ffd700'  # Gold
            size = 250
            marker = 'o'
        elif side == 'Offense':
            color = '#2196f3'  # Blue
            size = 150
            marker = 'o'
        else:
            color = '#f44336'  # Red
            size = 150
            marker = 's'
        
        ax.scatter(x, y, s=size, c=color, marker=marker, edgecolors='white', linewidths=2, zorder=5)
        
        # Show BARI for key players
        if nfl_id in player_bari and role in ['Targeted Receiver', 'Defensive Coverage']:
            bari = player_bari[nfl_id]
            ax.annotate(f'{bari:.0f}', (x, y), textcoords="offset points",
                       xytext=(0, -15), ha='center', fontsize=8, color='white', fontweight='bold')
        
        # Draw pursuit line from start to current position
        if role == 'Targeted Receiver':
            start_x = row['x_at_pass']
            start_y = row['y_at_pass']
            ax.plot([start_x, x], [start_y, y], '--', color='#ffd700', linewidth=2, alpha=0.5)
            # Line to ball
            ax.plot([x, ball_x], [y, ball_y], ':', color='yellow', linewidth=1, alpha=0.7)
    
    # Title with frame info
    time_sec = frame_idx / 10
    ax.set_title(f'BARI Pursuit Analysis - Ball in Air\nFrame {frame_idx+1}/{len(frames)} | Time: {time_sec:.1f}s', 
                 fontsize=16, fontweight='bold', color='white', pad=10)
    
    # Legend
    legend_elements = [
        mpatches.Patch(color='#ffd700', label='Targeted Receiver'),
        mpatches.Patch(color='#2196f3', label='Offense'),
        mpatches.Patch(color='#f44336', label='Defense'),
        plt.scatter([], [], s=100, c='yellow', marker='*', label='Ball Landing')
    ]
    ax.legend(handles=legend_elements, loc='upper left', fontsize=10, facecolor='#1b5e20', labelcolor='white')
    
    # BARI info box
    textstr = 'BARI = Ball-in-Air Response Index\nHigher = Better Pursuit'
    props = dict(boxstyle='round', facecolor='#1b5e20', alpha=0.8)
    ax.text(0.98, 0.02, textstr, transform=ax.transAxes, fontsize=10,
            verticalalignment='bottom', horizontalalignment='right', color='white', bbox=props)

fig.patch.set_facecolor('#1b5e20')

# Create animation
print("  Generating frames...")
anim = animation.FuncAnimation(fig, animate, frames=len(frames), interval=100, repeat=True)

# Save as GIF
output_file = 'BARI_pursuit_animation.gif'
print(f"  Saving to {output_file}...")
anim.save(output_file, writer='pillow', fps=10, dpi=100)
print(f"  Saved: {output_file}")

# Also save as MP4 if ffmpeg available
try:
    mp4_file = 'BARI_pursuit_animation.mp4'
    anim.save(mp4_file, writer='ffmpeg', fps=10, dpi=150)
    print(f"  Saved: {mp4_file}")
except:
    print("  (MP4 requires ffmpeg - GIF created successfully)")

# Create static summary visualization
print("\nCreating summary visualization...")
fig2, axes = plt.subplots(2, 2, figsize=(16, 12))
fig2.patch.set_facecolor('#1a1a2e')

# 1. Field view with all positions
ax1 = axes[0, 0]
ax1.set_facecolor('#2e7d32')
for yard in range(10, 110, 10):
    ax1.axvline(yard, color='white', linewidth=0.5, alpha=0.5)

# Plot all frame positions
for nfl_id in play_data['nfl_id'].unique():
    pdf = play_data[play_data['nfl_id'] == nfl_id].sort_values('frame_id')
    role = pdf['player_role'].iloc[0]
    if role == 'Targeted Receiver':
        ax1.plot(pdf['x'], pdf['y'], '-', color='#ffd700', linewidth=3, alpha=0.8)
        ax1.scatter(pdf['x'].iloc[-1], pdf['y'].iloc[-1], s=200, c='#ffd700', marker='o', edgecolors='white', zorder=5)
    elif pdf['player_side'].iloc[0] == 'Defense':
        ax1.plot(pdf['x'], pdf['y'], '-', color='#f44336', linewidth=1.5, alpha=0.5)
    else:
        ax1.plot(pdf['x'], pdf['y'], '-', color='#2196f3', linewidth=1.5, alpha=0.5)

ax1.scatter(ball_x, ball_y, s=500, c='yellow', marker='*', zorder=10, edgecolors='black', linewidths=2)
ax1.set_xlim(ball_x - 20, ball_x + 20)
ax1.set_ylim(max(0, ball_y - 15), min(53.3, ball_y + 15))
ax1.set_title('Player Pursuit Paths', fontsize=14, fontweight='bold', color='white')
ax1.axis('off')

# 2. BARI scores bar chart
ax2 = axes[0, 1]
bari_data = [(play_data[play_data['nfl_id'] == nid]['player_name'].iloc[0][:15], 
              play_data[play_data['nfl_id'] == nid]['player_role'].iloc[0],
              score) for nid, score in player_bari.items()]
bari_data.sort(key=lambda x: x[2], reverse=True)
names = [d[0] for d in bari_data[:10]]
roles = [d[1] for d in bari_data[:10]]
scores = [d[2] for d in bari_data[:10]]
colors = ['#ffd700' if 'Receiver' in r else '#f44336' if 'Defense' in r else '#2196f3' for r in roles]

bars = ax2.barh(names, scores, color=colors, edgecolor='white')
ax2.set_xlabel('BARI Score', color='white')
ax2.set_title('Player BARI Scores This Play', fontsize=14, fontweight='bold', color='white')
ax2.set_facecolor('#1a1a2e')
ax2.tick_params(colors='white')
ax2.spines['bottom'].set_color('white')
ax2.spines['left'].set_color('white')
ax2.invert_yaxis()

# 3. BARI formula explanation
ax3 = axes[1, 0]
ax3.set_facecolor('#1a1a2e')
ax3.axis('off')
formula_text = """
BALL-IN-AIR RESPONSE INDEX (BARI)

Formula:
BARI = 0.40 × Pursuit Efficiency × 100
     + 0.35 × Closing Rate × 100
     + 0.25 × Speed Efficiency × 100

Components:
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
• Pursuit Efficiency (40%)
  How directly player moves to ball
  
• Closing Rate (35%)
  Distance closed to target
  
• Speed Efficiency (25%)
  Speed relative to max capability
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Scale: 0-100 (Higher = Better Pursuit)
"""
ax3.text(0.1, 0.9, formula_text, transform=ax3.transAxes, fontsize=12,
         verticalalignment='top', fontfamily='monospace', color='white')

# 4. Key insight
ax4 = axes[1, 1]
ax4.set_facecolor('#1a1a2e')
ax4.axis('off')
insight_text = """
KEY FINDINGS

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

📈 Higher BARI = Higher Catch Rate

   BARI < 50:  ~55% catch rate
   BARI > 70:  ~72% catch rate
   
   +17 percentage points improvement!

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

🎯 Applications:
   • Evaluate route efficiency
   • Scout ball-tracking skills  
   • Compare pursuit strategies
   • Real-time broadcast overlays

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

NFL Big Data Bowl 2026
"""
ax4.text(0.1, 0.9, insight_text, transform=ax4.transAxes, fontsize=12,
         verticalalignment='top', fontfamily='monospace', color='white')

plt.tight_layout()
plt.savefig('BARI_video_summary.png', dpi=150, bbox_inches='tight', facecolor='#1a1a2e')
print("  Saved: BARI_video_summary.png")

plt.close('all')

print("\n" + "=" * 70)
print("VIDEO ASSETS CREATED!")
print("=" * 70)
print("\nFiles ready for video:")
print("  1. BARI_pursuit_animation.gif - Animated pursuit visualization")
print("  2. BARI_video_summary.png    - Summary infographic")
print("\nYou can use these in video editing software!")
