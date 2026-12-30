
import streamlit as st
import pandas as pd
import plotly.express as px
from pathlib import Path

st.set_page_config(
    page_title="US Top 50 | Music Analytics",
    page_icon="🎧",
    layout="wide"
)

PURPLE = "#895BC1"
COLORS = ["#B58AE8", "#895BC1", "#D0B4F5", "#65418A", "#E2C8FF"]

st.markdown("""
<style>
.stApp {background:white; color:#252033;}
[data-testid="stSidebar"] {background:#f2eafa;}
[data-testid="stMetric"] {background:#f4edfc; padding:15px;}
h1,h2,h3 {color:#65418A;}
</style>
""", unsafe_allow_html=True)


@st.cache_data
def load_data():
    files = [
        "Atlantic_United_States.csv",
        "Atlantic_United_States (1).csv"
    ]
    file = next((f for f in files if Path(f).exists()), None)

    if file is None:
        st.error("Dataset file not found.")
        st.stop()

    df = pd.read_csv(file)
    df.columns = df.columns.str.strip().str.lower()

    required = ["date", "position", "song", "artist"]

    if not all(col in df.columns for col in required):
        st.error("Dataset is missing required columns.")
        st.stop()

    df["date"] = pd.to_datetime(
        df["date"], dayfirst=True, errors="coerce"
    )
    df["position"] = pd.to_numeric(
        df["position"], errors="coerce"
    )

    for col in ["popularity", "duration_ms"]:
        if col not in df:
            df[col] = 0
        df[col] = pd.to_numeric(df[col], errors="coerce")

    df["is_explicit"] = df.get("is_explicit", "Unknown")
    df["album_type"] = df.get("album_type", "Unknown")

    df = df.dropna(subset=required).drop_duplicates()
    df["duration_minutes"] = df["duration_ms"] / 60000

    return df


df = load_data()

st.title("🎧 US Top 50 Playlist Analysis")
st.caption("Explore song rankings, artist performance and music trends.")

# SIDEBAR FILTERS
st.sidebar.header("Filters")

start = df["date"].min().date()
end = df["date"].max().date()

dates = st.sidebar.date_input("Date range", (start, end))
artists = sorted(df["artist"].dropna().unique())
chosen = st.sidebar.multiselect("Select artists", artists)

if len(dates) == 2:
    data = df[df["date"].dt.date.between(dates[0], dates[1])]
else:
    data = df.copy()

if chosen:
    data = data[data["artist"].isin(chosen)]

if data.empty:
    st.warning("No records match the selected filters.")
    st.stop()

# KPI SECTION
st.subheader("Overview")

a, b, c, d = st.columns(4)

a.metric("Total Records", f"{len(data):,}")
b.metric("Unique Songs", data["song"].nunique())
c.metric("Total Artists", data["artist"].nunique())
d.metric("Average Popularity", f"{data['popularity'].mean():.1f}")

# KEY INSIGHTS
st.subheader("Key Insights")

top_artist = data["artist"].value_counts().idxmax()

longest = data.groupby(
    ["song", "artist"]
)["date"].nunique().idxmax()

popular = data.groupby(
    "artist"
)["popularity"].mean().idxmax()

x, y, z = st.columns(3)

x.info(f"Most appearances: {top_artist}")
y.info(f"Longest chart presence: {longest[0]}")
z.info(f"Highest average popularity: {popular}")

# SELECTED ARTIST SONGS
st.subheader("Selected Artist Songs")

cols = ["date", "song", "artist", "position", "popularity"]

st.dataframe(
    data[cols].head(100),
    use_container_width=True
)

# MONTHLY RANKING TRENDS
st.subheader("Monthly Ranking Trends")

monthly = data.copy()
monthly["Month"] = monthly["date"].dt.to_period("M").astype(str)

trend = monthly.groupby(
    "Month", as_index=False
)["position"].mean()

fig = px.line(
    trend,
    x="Month",
    y="position",
    markers=True,
    title="Average Song Position by Month"
)

fig.update_yaxes(autorange="reversed")
fig.update_layout(colorway=COLORS, height=380)

st.plotly_chart(fig, use_container_width=True)

# TOP 10 ARTISTS
st.subheader("Top 10 Artists by Playlist Appearances")

top10 = df["artist"].value_counts().head(10).reset_index()
top10.columns = ["Artist", "Appearances"]

fig = px.bar(
    top10,
    x="Appearances",
    y="Artist",
    orientation="h",
    color_discrete_sequence=[PURPLE],
    text="Appearances"
)

fig.update_traces(textposition="outside")

fig.update_layout(
    height=450,
    plot_bgcolor="white",
    paper_bgcolor="white",
    yaxis={"categoryorder": "total ascending"},
    xaxis_title="Appearances",
    yaxis_title="Artist",
    showlegend=False
)

st.plotly_chart(fig, use_container_width=True)

# LONGEST CHART PRESENCE
st.subheader("Longest Chart Presence")

days = data.groupby(
    ["song", "artist"]
).agg(
    Chart_Days=("date", "nunique"),
    Best_Position=("position", "min")
).reset_index().nlargest(10, "Chart_Days")

st.dataframe(days, use_container_width=True)

# ARTIST POPULARITY
st.subheader("Artist Popularity")

pop = data.groupby("artist")["popularity"].mean()
pop = pop.sort_values(ascending=False).head(10).reset_index()

fig = px.bar(
    pop,
    x="artist",
    y="popularity",
    color="popularity",
    color_continuous_scale="Purples"
)

fig.update_layout(height=380, xaxis_tickangle=-30)

st.plotly_chart(fig, use_container_width=True)

# EXPLICIT CONTENT
st.subheader("Explicit Content Analysis")

explicit = data["is_explicit"].astype(str).str.lower()

explicit = explicit.map({
    "true": "Explicit",
    "1": "Explicit",
    "yes": "Explicit",
    "false": "Non-Explicit",
    "0": "Non-Explicit",
    "no": "Non-Explicit"
}).fillna("Unknown")

counts = explicit.value_counts()

fig = px.pie(
    names=counts.index,
    values=counts.values,
    hole=0.45,
    color_discrete_sequence=COLORS
)

st.plotly_chart(fig, use_container_width=True)

# ALBUM TYPE
st.subheader("Album Type Analysis")

album = data["album_type"].fillna("Unknown").value_counts()

fig = px.bar(
    x=album.index,
    y=album.values,
    labels={"x": "Album Type", "y": "Songs"},
    color=album.values,
    color_continuous_scale="Purples"
)

st.plotly_chart(fig, use_container_width=True)

# SONG DURATION
st.subheader("Song Duration Analysis")

duration = data[data["duration_minutes"] > 0]

if not duration.empty:
    fig = px.histogram(
        duration,
        x="duration_minutes",
        nbins=20
    )
    st.plotly_chart(fig, use_container_width=True)

# COMPLETE DATASET
st.subheader("Complete Dataset")

st.dataframe(data, use_container_width=True)

st.download_button(
    "Download filtered dataset",
    data.to_csv(index=False).encode("utf-8"),
    "us_top_50_filtered.csv",
    "text/csv"
)

st.caption("US Top 50 Playlist Analysis | Built with Python and Streamlit")
