import streamlit as st
import pandas as pd
from io import StringIO
import csv

def find_clusters(df, from_col, to_col):
    # Build undirected edges list by including reverse edges
    edges = pd.concat([
        df[[from_col, to_col]],
        df[[to_col, from_col]].rename(columns={to_col: from_col, from_col: to_col})
    ]).drop_duplicates()

    # Build adjacency list
    adjacency = {}
    for _, row in edges.iterrows():
        adjacency.setdefault(row[from_col], set()).add(row[to_col])
        adjacency.setdefault(row[to_col], set()).add(row[from_col])

    # BFS/DFS to find connected components and assign clusterid (min id in cluster)
    visited = set()
    cluster_map = {}

    # Custom comparator to pick smallest (numerically, lex order)
    def min_id(ids):
        try:
            # Attempt numeric comparison on last part if format consistent (MT-170-XXXXX)
            # Extract last number part after last dash and compare numerically
            def extract_num(id_str):
                return int(id_str.split('-')[-1])
            return min(ids, key=extract_num)
        except:
            # Fallback lexicographical
            return min(ids)

    nodes = list(adjacency.keys())

    for node in nodes:
        if node not in visited:
            stack = [node]
            cluster_nodes = set()
            while stack:
                n = stack.pop()
                if n not in visited:
                    visited.add(n)
                    cluster_nodes.add(n)
                    stack.extend(adjacency.get(n, []))
            cluster_id = min_id(cluster_nodes)
            for cn in cluster_nodes:
                cluster_map[cn] = cluster_id

    # Map clusterid for each edge row by from_col value (or can also choose to use min of from and to)
    df['clusterid'] = df[from_col].map(cluster_map)
    return df

st.title("MDM Cluster ID Assignment")

uploaded_file = st.file_uploader("Upload CSV file", type=["csv"])

if uploaded_file is not None:
    df = pd.read_csv(uploaded_file)
    st.write("Sample data loaded:")
    st.dataframe(df.head())

    # Let user choose from and to columns
    cols = df.columns.tolist()
    from_col = st.selectbox("Select 'Match From' field", cols)
    to_col = st.selectbox("Select 'Match To' field", cols, index=1 if len(cols) > 1 else 0)

    if st.button("Generate Report"):
        result_df = find_clusters(df, from_col, to_col)
        st.write("Result with clusterid assigned:")
        st.dataframe(result_df)

        # Prepare CSV for download
        csv_data = result_df.to_csv(index=False)
        st.download_button(
            label="Download Report",
            data=csv_data,
            file_name='clustered_material_matches.csv',
            mime='text/csv'
        )
