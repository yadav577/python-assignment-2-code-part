import pandas as pd
import argparse
import json
import os
import sys

def generate_quality_report(df):
    """Generates a data quality report showing missing values and data types."""
    print("\n" + "="*40)
    print("       DATA QUALITY REPORT")
    print("="*40)
    print(f"Total Rows: {len(df)}")
    print(f"Total Columns: {len(df.columns)}\n")
    
    report_df = pd.DataFrame({
        'Data Type': df.dtypes,
        'Missing Values': df.isnull().sum(),
        'Missing %': (df.isnull().sum() / len(df) * 100).round(2)
    })
    
    print(report_df)
    print("="*40 + "\n")

def load_data(input_file, input_format):
    """Loads data based on the specified format."""
    try:
        if input_format == 'csv':
            return pd.read_csv(input_file)
        elif input_format == 'excel':
            return pd.read_excel(input_file)
        elif input_format == 'json':
            # Handling nested JSON structures by flattening them
            with open(input_file, 'r') as f:
                data = json.load(f)
            # json_normalize flattens nested dictionaries
            return pd.json_normalize(data)
        elif input_format == 'text':
            # Assuming tab-separated values for plain text tabular data
            return pd.read_csv(input_file, sep='\t')
        else:
            raise ValueError("Unsupported input format.")
    except Exception as e:
        print(f"Error loading file: {e}")
        sys.exit(1)

def save_data(df, output_file, output_format):
    """Saves data to the specified format."""
    try:
        if output_format == 'csv':
            df.to_csv(output_file, index=False)
        elif output_format == 'excel':
            df.to_excel(output_file, index=False)
        elif output_format == 'json':
            df.to_json(output_file, orient='records', indent=4)
        elif output_format == 'text':
            df.to_csv(output_file, sep='\t', index=False)
        else:
            raise ValueError("Unsupported output format.")
        print(f"Successfully saved converted data to: {output_file}")
    except Exception as e:
        print(f"Error saving file: {e}")
        sys.exit(1)

def main():
    # Design a command-line interface (CLI)
    parser = argparse.ArgumentParser(description="Universal Data Format Converter")
    
    parser.add_argument('-i', '--input', required=True, help="Path to the input file")
    parser.add_argument('-o', '--output', required=True, help="Path to the output file")
    parser.add_argument('-if', '--informat', choices=['csv', 'json', 'excel', 'text'], required=True, help="Input file format")
    parser.add_argument('-of', '--outformat', choices=['csv', 'json', 'excel', 'text'], required=True, help="Output file format")
    
    args = parser.parse_args()

    if not os.path.exists(args.input):
        print(f"Error: The file '{args.input}' does not exist.")
        sys.exit(1)

    print(f"Loading {args.informat.upper()} file...")
    df = load_data(args.input, args.informat)

    # Generate the requested data quality report
    generate_quality_report(df)

    print(f"Converting and saving to {args.outformat.upper()}...")
    save_data(df, args.output, args.outformat)

if __name__ == "__main__":
    main()