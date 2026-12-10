#!/bin/bash
#SBATCH --job-name=preprocessing
#SBATCH --output=slurm_logs/%x_%j.out  # Save output log
#SBATCH --priority=1
#SBATCH --error=slurm_logs/%x_%j.err   # Save error log
#SBATCH --time=08:00:00  # Set max runtime (HH:MM:SS)
#SBATCH --cpus-per-task=4  # Request 8 CPU cores
#SBATCH --mem=60GB       # Request 32GB RAM
#SBATCH --ntasks=1      # Number of tasks

source ~/.bashrc

python -m preprocessing --sub $1 

# Print job completion message
echo "preprocessing job completed!"
