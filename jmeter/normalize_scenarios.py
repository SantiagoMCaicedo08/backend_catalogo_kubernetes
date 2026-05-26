import pandas as pd
from pathlib import Path

p = Path('jmeter/scenarios.csv')
df = pd.read_csv(p)

# Normalize node names
node_map = {
    '10.6.101.155': 'gp10',
    '10.6.101.150': 'gp5',
    '10.6.101.152': 'gp7'
}

def normalize_node(x):
    if pd.isna(x):
        return x
    x = str(x)
    return node_map.get(x, x)

# Normalize replicas to integer
if 'replicas' in df.columns:
    df['replicas'] = pd.to_numeric(df['replicas'], errors='coerce').astype('Int64')

# Normalize nodes
if 'nodes' in df.columns:
    df['nodes'] = df['nodes'].apply(normalize_node)

# Normalize scenario text
df['scenario'] = df.apply(lambda row: f"{row['nodes']} - {row['replicas']} replicas" if pd.notna(row.get('nodes')) and pd.notna(row.get('replicas')) else row.get('scenario'), axis=1)

# Drop exact duplicate files keeping latest
df = df.sort_values('file').drop_duplicates(subset=['file'], keep='last')

# Save back
p.write_text(df.to_csv(index=False))
print('Normalized scenarios written to', p)
