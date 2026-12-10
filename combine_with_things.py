import os
import pandas as pd
from tqdm import tqdm
import shutil

root = "/srv/eeg_reconstruction/shared/data/preprocessed_data/"
dataset1 = "things_eeg2"
dataset2 = "Alljoined-1.7M"
combined_dataset = "THINGS-EEG2+Alljoined-1.7M"
dataset1_subjects = range(1, 11)
dataset2_subjects = range(1, 21)
os.makedirs(os.path.join(root, combined_dataset), exist_ok=True)
for subject in tqdm(dataset1_subjects):
    os.makedirs(
        os.path.join(root, combined_dataset, f"sub-{subject:02}"),
        exist_ok=True,
    )
    src = os.path.join(
        root,
        dataset1,
        f"sub-{subject:02}",
        "preprocessed_eeg_training_flat_32chan.npy",
    )
    dst = os.path.join(
        root,
        combined_dataset,
        f"sub-{subject:02}",
        "preprocessed_eeg_training_flat.npy",
    )
    src_test = os.path.join(
        root,
        dataset1,
        f"sub-{subject:02}",
        "preprocessed_eeg_test_flat_32chan.npy",
    )
    dst_test = os.path.join(
        root,
        combined_dataset,
        f"sub-{subject:02}",
        "preprocessed_eeg_test_flat.npy",
    )
    shutil.copyfile(src_test, dst_test)
    shutil.copyfile(src, dst)
    df = pd.read_parquet(
        os.path.join(
            root, dataset1, f"sub-{subject:02}", "experiment_metadata.parquet"
        )
    )
    df["image_path"] = df["image_path"].str.replace("repr_eeg2", "things_eeg2")
    df.to_parquet(
        os.path.join(
            root,
            combined_dataset,
            f"sub-{subject:02}",
            "experiment_metadata.parquet",
        )
    )
for subject in tqdm(dataset2_subjects):
    os.makedirs(
        os.path.join(
            root,
            combined_dataset,
            f"sub-{len(dataset1_subjects) + subject:02}",
        ),
        exist_ok=True,
    )
    src = os.path.join(
        root,
        dataset2,
        f"sub-{subject:02}",
        "preprocessed_eeg_training_flat.npy",
    )
    dst = os.path.join(
        root,
        combined_dataset,
        f"sub-{len(dataset1_subjects) + subject:02}",
        "preprocessed_eeg_training_flat.npy",
    )
    src_test = os.path.join(
        root, dataset2, f"sub-{subject:02}", "preprocessed_eeg_test_flat.npy"
    )
    dst_test = os.path.join(
        root,
        combined_dataset,
        f"sub-{len(dataset1_subjects) + subject:02}",
        "preprocessed_eeg_test_flat.npy",
    )
    shutil.copyfile(src_test, dst_test)
    shutil.copyfile(src, dst)
    exp_meta_path = os.path.join(
        root, dataset2, f"sub-{subject:02}", "experiment_metadata.parquet"
    )
    exp_meta_df = pd.read_parquet(exp_meta_path, engine="pyarrow")
    new_subject = len(dataset1_subjects) + subject
    exp_meta_df["subject"] = new_subject
    dest_meta_path = os.path.join(
        root,
        combined_dataset,
        f"sub-{new_subject:02}",
        "experiment_metadata.parquet",
    )
    exp_meta_df.to_parquet(dest_meta_path, engine="pyarrow")
