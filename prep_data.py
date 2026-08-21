import gzip
import csv
import os

input_file = "soc-pokec-relationships.txt.gz"
output_file = "pokec_subset.csv"
LIMIT = 200000

def prepare_dataset():
    if not os.path.exists(input_file):
        print(f"Error: Could not find {input_file}. Please ensure it is in the same folder.")
        return

    print(f"Extracting first {LIMIT} relationships from the compressed archive...")

    # Open the gzipped file in read-text mode and output to a standard CSV
    with gzip.open(input_file, 'rt') as f_in, open(output_file, 'w', newline='') as f_out:
        writer = csv.writer(f_out)
        writer.writerow(["source", "target"])  # Create column headers
        
        for i, line in enumerate(f_in):
            if i >= LIMIT:
                break
            
            # The SNAP dataset is tab-separated
            nodes = line.strip().split('\t')
            if len(nodes) == 2:
                writer.writerow(nodes)

    print(f"Successfully saved {LIMIT} relationships to {output_file}")

if __name__ == "__main__":
    prepare_dataset()