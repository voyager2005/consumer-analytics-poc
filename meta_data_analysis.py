import pandas as pd 

data_path1 = r"C:\Users\Akshat - Personal\Visual Studio Code\ConsumerAnalytics\ga4_events.csv"
data_path2 = r"C:\Users\Akshat - Personal\Visual Studio Code\ConsumerAnalytics\ga4_sessions.csv"
data_path3 = r"C:\Users\Akshat - Personal\Visual Studio Code\ConsumerAnalytics\ga4_transactions.csv"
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
