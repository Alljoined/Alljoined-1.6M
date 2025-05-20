import os
import numpy as np
import pandas as pd
import itertools
import mne
from mne.channels import find_ch_adjacency
from mne.stats import spatio_temporal_cluster_1samp_test
from all_categories import get_categories
from preprocessing_utils import read_eeg_data, epoching, Configs, compute_dropped_trials
import pickle
from pathlib import Path

# --------------- CONFIG ------------------

PROJECT_DIR = "/srv/eeg_reconstruction/shared/data/"
DATASET = "Alljoined-1.6M"
SUBJECTS = np.arange(1, 21)  # For testing
MIN_TRIALS = 100000
SFREQ = 250
N_CHANNELS = 32  # Adjust to your actual data
OUTPUT_FILE = f"cluster_results_subs_{'_'.join(map(str, SUBJECTS))}.pkl"
SAVE_DIR = "cluster_erp_outputs"
LOAD_RESULTS = True

# --------------- HELPERS ------------------

def load_subject_data(sub):

    base_path = os.path.join(PROJECT_DIR, "preprocessed_data", DATASET, f"sub-{sub:02d}")
        
    test = np.load(os.path.join(base_path, "preprocessed_eeg_test_flat.npy"), allow_pickle=True)
    train = np.load(os.path.join(base_path, "preprocessed_eeg_training_flat.npy"), allow_pickle=True)
    eeg = np.concatenate([test['preprocessed_eeg_data'],train['preprocessed_eeg_data']])

    meta = pd.read_parquet(os.path.join(base_path, "experiment_metadata.parquet"))
    df = meta

    return eeg, df

def get_condition_erp(epoched_data, df, condition, min_trials):
    df = df[df['dropped'] == False]
    print(condition)
    trials = epoched_data[df['super_category'] == condition]
    # if len(trials) < min_trials:
    #     return None
    return trials.mean(axis=0)

def get_subject_diffs(cat1, cat2):
    diffs = []
    for sub in SUBJECTS:
        if sub == 8:
            continue
        eeg, df = load_subject_data(sub)
        erp1 = get_condition_erp(eeg, df, cat1, MIN_TRIALS)
        erp2 = get_condition_erp(eeg, df, cat2, MIN_TRIALS)
        if erp1 is None or erp2 is None:
            print(f"[Sub-{sub:02d}] Skipping {cat1} vs {cat2} (not enough trials)")
            continue
        diff = erp1 - erp2
        diffs.append(diff)
    return np.stack(diffs) if diffs else None

def run_cluster_test(X, info):

    print(X.shape)
    adjacency, _ = find_ch_adjacency(info, ch_type='eeg')
    X = X.transpose(0,2,1)
    #X = X[:, :, :, np.newaxis]  # shape: (n_subjects, n_channels, n_times, 1)
    print("Running cluster-based test...")
    T_obs, clusters, p_vals, _ = spatio_temporal_cluster_1samp_test(
        X,
        threshold=None,
        tail=0,
        adjacency=adjacency,
        n_permutations=1000,
        n_jobs=1,
        out_type='mask'
    )
    return T_obs, clusters, p_vals


def print_sig_table(clusters, cluster_p_values,tf_diff_data,sfreq,thresh,stimulus,sig):
    df = []
    summary_data = []
    for i_c, c in enumerate(clusters):
        if cluster_p_values[i_c] <= sig:
            print('Found significant cluster')
            
            first_index, last_index = find_first_last_true(c)

            start_time = first_index
            end_time = last_index
            middle_time = (start_time + end_time) / 2

            sig_chan_bool = np.any(clusters[i_c],axis=0)
            
            this_data = tf_diff_data
            #print(this_data.shape)
            max_peak = np.max(this_data[sig_chan_bool,first_index:last_index])
            min_peak = np.min(this_data[sig_chan_bool,first_index:last_index])
            peak = max_peak if np.abs(max_peak) >= np.abs(min_peak) else min_peak
            chan_peak = np.where(this_data[sig_chan_bool]==peak)
            
            sig_chans = np.array(nearest_10_20_names)[sig_chan_bool]
            
            summary_data.append({
                'Stimulus': stimulus,
                'Cluster ID': i_c,
                'Start Time (s)': start_time * 1000 / sfreq,
                'End Time (s)': end_time * 1000 / sfreq,
                'P-Value': cluster_p_values[i_c],
                'Peak Voltage Difference (µV)': peak,
                'Channel Peak': nearest_10_20_names[chan_peak[0][0]],
                'Peak Latency': chan_peak[1][0] * 1000 / sfreq,
                'Sig. Channels': sig_chans,
            })
            df = pd.DataFrame(summary_data)
    
    return df


def find_significant_regions(significant_mask, sfreq=512,time0=-0.5):
    """
    Extract pairs of time points where the significant mask is True.

    Parameters:
    - significant_mask (ndarray): Boolean array indicating significant clusters.
    - sfreq (float): Sampling frequency of the data.

    Returns:
    - highlights (list of tuples): List of time points (start, end) for significant regions.
    """
    highlights = []

    # Compute time resolution dynamically based on sampling rate
    time_resolution = 1/ sfreq  # Duration of each sample in seconds

    # Reduce mask to 2D by checking any True across clusters
    mask_flat = np.any(significant_mask, axis=0)

    # Identify where significant regions start and end
    starts = np.where(np.diff(mask_flat.astype(int)) == 1)[0] + 1
    ends = np.where(np.diff(mask_flat.astype(int)) == -1)[0]
    print('Sig. region starts in bin',starts)
    print('Sig. region ends in bin',ends)

    # Handle edge cases
    if mask_flat[0]:  # If the first element is True, region starts at index 0
        starts = np.insert(starts, 0, 0)
    if mask_flat[-1]:  # If the last element is True, region extends to the last index
        ends = np.append(ends, len(mask_flat) - 1)

    # Convert indices to time points using the time resolution
    for start, end in zip(starts, ends):
        start_time = (start * time_resolution) - np.abs(time0)
        end_time = (end * time_resolution) - np.abs(time0)
        highlights.append((start_time, end_time))  # Time in seconds

    return highlights if highlights else [(0, 0)]

import re

# --------------- MAIN ------------------
RESULT_FILE = "cluster_results_all_subs-household_items_and_furniture-toys_and_games.pkl"

with open(RESULT_FILE, "rb") as f:
    cluster_results = pickle.load(f)

#def main():
categories = get_categories()

data_dir = project_dir = f"/srv/eeg_reconstruction/shared/data/raw_eeg/Alljoined-1.6M/sub-01/session_01/"
block = 1
epochs = read_eeg_data(
    os.path.join(data_dir, f"block_{block:02d}"), verbose=True
)

info = epochs.info
results = {}
table_df = []
for cat1, cat2 in itertools.combinations(categories, 2):
    
    print(f"\n--- {cat1} vs {cat2} ---")
    pair = (cat1, cat2)
    
    
    if LOAD_RESULTS == False:
        if diffs is None or diffs.shape[0] < 2:
            print("Not enough subjects for statistical test.")
            continue
        diffs = get_subject_diffs(cat1, cat2)

        T_obs, clusters, p_vals = run_cluster_test(diffs, info)
        results[(cat1, cat2)] = {
            'T_obs': T_obs,
            'clusters': clusters,
            'p_vals': p_vals,
        }
        print(f"\nSaving results to: {OUTPUT_FILE}")
        with open(OUTPUT_FILE, 'wb') as f:
            pickle.dump(results, f)
        
        grand_avg = diffs.mean(axis=0)  # (n_channels, n_times)
    else:

        # --- Grand-average ERP difference ---
        output_file = f"diff_grand_avg_{pair}_mvnn"

        with open(output_file, "rb") as file:
            grand_avg = pickle.load(file)

    evoked = mne.EvokedArray(grand_avg, info, tmin=0)

    # --- Extract significant mask ---
    T_obs = cluster_results[pair]['T_obs']
    clusters = cluster_results[pair]['clusters']
    p_vals = cluster_results[pair]['p_vals']

    sig_mask = np.zeros(T_obs.shape, dtype=bool)
    for i, c in enumerate(clusters):
        if p_vals[i] < 0.05:
            sig_mask |= c

    # Convert to shape (n_channels, n_times)
    mask = sig_mask.astype(bool)

    # Plot with masking
    print(f"Plotting {cat1} vs {cat2} with significant mask...")

    output_file = f"diff_grand_avg_{pair}_mvnn"
    with open(output_file, "wb") as f:
        pickle.dump(grand_avg, f, protocol=pickle.HIGHEST_PROTOCOL)

    mask_params = dict(marker='o', markerfacecolor='w', markeredgecolor='k', linewidth=0, markersize=8)
    topomap_args = {'mask':mask.T,'mask_params':mask_params}

    highlights = find_significant_regions(mask.transpose(1,0), sfreq=250,time0=0)            
    if ~np.any(p_vals <= 0.05):# and np.sum(c) > 2:
        highlights = [0,0]
    ts_args = dict(gfp=True,highlight=highlights,units=dict(eeg='uV'),unit=True)#,ylim=dict(eeg=[-10000000, 10000000]))
            
    cleaned1 = re.sub(r"_", " ", cat1)
    cleaned1 = re.sub(r"\s+", " ", cleaned1).strip()
    formatted1 = cleaned1.title()

    cleaned2 = re.sub(r"_", " ", cat2)
    cleaned2 = re.sub(r"\s+", " ", cleaned2).strip()
    formatted2 = cleaned2.title()

    table_df.extend(print_sig_table(clusters, p_vals,evoked.data,250,0.05,pair,0.05))

    fig = evoked.plot_joint(
        title=f"Significant Clusters for Metacategory Contrast: {formatted1} vs {formatted2}",
        times= [0.1, 0.15, 0.2, 0.25,0.3, 0.35,0.4],
        topomap_args= topomap_args,
        ts_args = ts_args,
        show=True
    )
    

    fig.savefig(os.path.join(SAVE_DIR, f"{cat1}_vs_{cat2}_mvnn.png"), dpi=150)
    plt.close(fig)