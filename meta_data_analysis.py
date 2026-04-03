import pandas as pd 
import csv
from itertools  import zip_longest

data_path1 = r"consumer-analytics-poc\ga4_events.csv"
data_path2 = r"consumer-analytics-poc\ga4_sessions.csv"
data_path3 = r"consumer-analytics-poc\ga4_transactions.csv"
df1 = pd.read_csv(data_path1)
df2 = pd.read_csv(data_path2)
df3 = pd.read_csv(data_path3)

print(f"{df1.head()}{df2.head()}{df3.head()}")

df1_cols = df1.columns
df2_cols = df2.columns
df3_cols = df3.columns

metadata = {"columns1" : df1_cols, "columns2" : df2_cols, "columns3" : df3_cols}

print("\n"*10)

for key in metadata: 
    print(key)
    print(f"\n, {metadata[key]}")
    print(f'\n')

# exporting this dictionary into csv
metadata_path = r"consumer-analytics-poc\metadata.csv"
with open(metadata_path, 'w', newline='') as f: 
    writer = csv.writer(f)
    writer.writerow(metadata.keys())
    writer.writerows(zip_longest(*metadata.values(), fillvalue=''))

# printing the length of each dataset
print(len(df1.columns))
print(len(df2.columns))
print(len(df3.columns))