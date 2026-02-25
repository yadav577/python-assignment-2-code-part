import pandas as pd
import numpy as np
import os
import time

CSV_FILENAME = "massive_dataset.csv"

def generate_large_csv(filename=CSV_FILENAME, total_rows=500000):
    """Generates a large CSV file to simulate big data."""
    if os.path.exists(filename):
        print(f"File '{filename}' already exists. Skipping generation.")
        return

    print(f"Generating {total_rows} rows of dummy data... Please wait.")
    
    # We even generate the data in chunks so we don't crash memory during creation!
    chunk_size = 100000 
    
    for i in range(0, total_rows, chunk_size):
        df = pd.DataFrame({
            'transaction_id': range(i, i + chunk_size),
            'product_category': np.random.choice(['Electronics', 'Clothing', 'Home', 'Books'], chunk_size),
            'price': np.random.uniform(10.0, 1000.0, chunk_size),
            'discount': np.random.uniform(0.0, 0.5, chunk_size),
            'unnecessary_text_column': ['This is a long string that wastes memory'] * chunk_size
        })
        
        # Write mode 'w' for the first chunk, append 'a' for the rest
        mode = 'w' if i == 0 else 'a'
        header = True if i == 0 else False
        df.to_csv(filename, mode=mode, header=header, index=False)
        
    file_size_mb = os.path.getsize(filename) / (1024 * 1024)
    print(f"✅ Created {filename} ({file_size_mb:.2f} MB)\n")

def process_large_dataset(filename=CSV_FILENAME):
    """22. Process CSV files that are larger than available system memory."""
    print("="*50)
    print("   STARTING CHUNK-BASED PROCESSING")
    print("="*50)
    
    # 25. Optimize file I/O operations for large-scale data
    # By only picking the columns we need, we ignore the 'unnecessary_text_column'
    columns_to_load = ['product_category', 'price']
    
    # Using 'category' for strings with few unique values saves massive amounts of RAM
    optimized_dtypes = {'product_category': 'category', 'price': 'float32'}
    
    # 23. Define the chunk size
    rows_per_chunk = 100000
    
    # Set up our aggregated variables (Lazy Evaluation strategy)
    total_revenue = 0
    total_rows = 0
    category_sales = pd.Series(dtype='float64')
    
    start_time = time.time()
    
    # The read_csv function now returns an iterator, not a DataFrame
    chunk_iterator = pd.read_csv(
        filename, 
        chunksize=rows_per_chunk, 
        usecols=columns_to_load, 
        dtype=optimized_dtypes
    )
    
    # 26. Track and display progress while processing large files
    for chunk_number, chunk in enumerate(chunk_iterator, start=1):
        
        # 24. Monitor and limit memory usage while processing large datasets
        memory_used_mb = chunk.memory_usage(deep=True).sum() / (1024 * 1024)
        print(f"⏳ Processing Chunk {chunk_number:02d} | Rows: {len(chunk)} | RAM Used: {memory_used_mb:.2f} MB")
        
        # --- Perform intermediate calculations on this specific chunk ---
        total_revenue += chunk['price'].sum()
        total_rows += len(chunk)
        
        # Group by category in this chunk, and add it to our running global total
        chunk_sales = chunk.groupby('product_category', observed=True)['price'].sum()
        category_sales = category_sales.add(chunk_sales, fill_value=0)
        
    end_time = time.time()
    
    print("\n" + "="*50)
    print("✅ PROCESSING COMPLETE!")
    print("="*50)
    print(f"Time Taken:        {end_time - start_time:.2f} seconds")
    print(f"Total Rows Parsed: {total_rows:,}")
    print(f"Total Revenue:     ${total_revenue:,.2f}")
    print("\nTotal Revenue by Category:")
    print(category_sales.apply(lambda x: f"${x:,.2f}").to_string())

def main():
    # 1. Create the dummy Big Data file
    generate_large_csv()
    
    # 2. Process it memory-efficiently
    process_large_dataset()

if __name__ == "__main__":
    main()