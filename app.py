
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
.stApp {
    background: white;
    color: #252033;
}
[data-testid="stSidebar"] {
    background: #f2eafa;
}
[data-testid="stMetric"] {
    background: #f4edfc;
    padding: 15px;
    border-radius: 10px;
}
h1, h2, h3 {
    color: #65418A;
}
</style>
""", unsafe_allow_html=True)


@st.cache_data
def load_data():
    files = [
        "Atlantic_United_States.csv",
        "Atlantic_United_States (1).csv"
    ]

    file = next(
        (f for f in files if Path(f).exists()),
        None
    )

    if file is None:
        st.error("Dataset file not found.")
        st.stop()

    df = pd.read_csv(file)
    df.columns = df.columns.str.strip().str.lower()

    required = ["date", "position", "song", "artist"]

    if not all(col in df.columns for col in required):
        st.error("Required columns are missing.")
        st.stop()

    df["date"] = pd.to_datetime(
        df["date"], dayfirst=True, errors="coerce"
    )

    df["position"] = pd.to_numeric(
        df["position"], errors="coerce"
    )

    for col in ["popularity", "duration_ms"]:
        if col not in df.columns:
            df[col] = pd.NA
        df[col] = pd.to_numeric(df[col], errors="coerce")

    if "is_explicit" not in df.columns:
        df["is_explicit"] = "Unknown"

    if "album_type" not in df.columns:
        df["album_type"] = "Unknown"

    df = df.dropna(
        subset=["date", "position", "song", "artist"]
    ).drop_duplicates()

    df["duration_minutes"] = df["duration_ms"] / 60000

    return df


df = load_data()

st.title("🎧 US Top 50 Playlist Analysis")
st.caption("Explore music trends, song rankings and artist performance.")

# SIDEBAR FILTERS
st.sidebar.header("Dashboard Filters")

start = df["date"].min().date()
end = df["date"].max().date()

dates = st.sidebar.date_input(
    "Select Date Range",
    (start, end)
)

artists = sorted(df["artist"].dropna().unique())

chosen = st.sidebar.multiselect(
    "Select Artists",
    artists
)

if len(dates) == 2:
    data = df[
        df["date"].dt.date.between(dates[0], dates[1])
    ]
else:
    data = df.copy()

if chosen:
    data = data[data["artist"].isin(chosen)]

if data.empty:
    st.warning("No records found for selected filters.")
    st.stop()

# KPI SECTION
st.subheader("Dashboard Overview")

a, b, c, d = st.columns(4)

a.metric("Total Records", f"{len(data):,}")
b.metric("Unique Songs", data["song"].nunique())
c.metric("Total Artists", data["artist"].nunique())

avg = data["popularity"].mean()

d.metric(
    "Average Popularity",
    f"{avg:.1f}" if pd.notna(avg) else "N/A"
)

# KEY INSIGHTS
st.subheader("Key Insights")

top_artist = data["artist"].value_counts().idxmax()

longest = data.groupby(
    ["song", "artist"]
)["date"].nunique().idxmax()

pop_data = data.dropna(subset=["popularity"])

popular = (
    pop_data.groupby("artist")["popularity"].mean().idxmax()
    if not pop_data.empty else "Not available"
)

x, y, z = st.columns(3)

x.info(f"Most appearances: {top_artist}")
y.info(f"Longest chart presence: {longest[0]}")
z.info(f"Highest popularity: {popular}")

# SELECTED ARTIST SONGS
st.subheader("Selected Artist Songs")

st.dataframe(
    data[[
        "date", "song", "artist", "position", "popularity"
    ]].head(100),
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
    text="Appearances",
    color_discrete_sequence=[PURPLE]
)

fig.update_traces(textposition="outside")

fig.update_layout(
    height=450,
    plot_bgcolor="white",
    paper_bgcolor="white",
    yaxis={"categoryorder": "total ascending"},
    showlegend=False
)

st.plotly_chart(fig, use_container_width=True)

# ARTIST POPULARITY
st.subheader("Artist Popularity")

pop_data = df.dropna(subset=["popularity"])

pop = pop_data.groupby(
    "artist", as_index=False
)["popularity"].mean()

pop = pop.sort_values(
    "popularity", ascending=False
).head(10)

if not pop.empty:
    fig = px.bar(
        pop,
        x="popularity",
        y="artist",
        orientation="h",
        text="popularity",
        color_discrete_sequence=[PURPLE]
    )

    fig.update_traces(
        texttemplate="%{text:.1f}",
        textposition="outside"
    )

    fig.update_layout(
        height=450,
        yaxis={"categoryorder": "total ascending"},
        xaxis_title="Average Popularity",
        yaxis_title="Artist",
        showlegend=False
    )

    st.plotly_chart(fig, use_container_width=True)
else:
    st.info("Popularity information is unavailable.")

# LONGEST CHART PRESENCE
st.subheader("Longest Chart Presence")

days = data.groupby(
    ["song", "artist"]
).agg(
    Chart_Days=("date", "nunique"),
    Best_Position=("position", "min")
).reset_index()

days = days.nlargest(10, "Chart_Days")

st.dataframe(days, use_container_width=True)

# TOP POPULAR SONGS
st.subheader("Top 10 Most Popular Songs")

songs = data.dropna(subset=["popularity"])

songs = songs.sort_values(
    "popularity", ascending=False
).drop_duplicates("song").head(10)

if not songs.empty:
    fig = px.bar(
        songs,
        x="popularity",
        y="song",
        orientation="h",
        color_discrete_sequence=[PURPLE],
        text="popularity"
    )

    fig.update_traces(textposition="outside")

    fig.update_layout(
        height=450,
        yaxis={"categoryorder": "total ascending"}
    )

    st.plotly_chart(fig, use_container_width=True)
else:
    st.info("Song popularity data is unavailable.")

# SONG RANKING HISTORY
st.subheader("Song Ranking History")

song_list = data[["song", "artist"]].drop_duplicates()

song_options = {
    f"{row.song} - {row.artist}": (row.song, row.artist)
    for row in song_list.itertuples()
}

selected = st.selectbox(
    "Choose a Song",
    list(song_options.keys())
)

song, artist = song_options[selected]

history = data[
    (data["song"] == song) &
    (data["artist"] == artist)
].sort_values("date")

fig = px.line(
    history,
    x="date",
    y="position",
    markers=True,
    title=f"Ranking History: {song}"
)

fig.update_yaxes(autorange="reversed")
fig.update_layout(height=380)

st.plotly_chart(fig, use_container_width=True)

# POPULARITY VS RANKING
st.subheader("Popularity vs Ranking")

compare = data.dropna(
    subset=["popularity", "position"]
)

if not compare.empty:
    fig = px.scatter(
        compare,
        x="popularity",
        y="position",
        color="artist",
        hover_data=["song"],
        title="Song Popularity and Chart Position"
    )

    fig.update_yaxes(autorange="reversed")
    fig.update_layout(height=450)

    st.plotly_chart(fig, use_container_width=True)
else:
    st.info("Not enough data for comparison.")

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
        nbins=20,
        title="Distribution of Song Durations",
        color_discrete_sequence=[PURPLE]
    )

    fig.update_layout(
        bargap=0.2,
        plot_bgcolor="white",
        paper_bgcolor="white",
        xaxis_title="Duration (Minutes)",
        yaxis_title="Number of Songs",
        height=400
    )

    st.plotly_chart(fig, use_container_width=True)
else:
    st.info("Song duration data is unavailable.")

# COMPLETE DATASET
st.subheader("Complete Dataset")

st.dataframe(data, use_container_width=True)

st.download_button(
    "Download Filtered Dataset",
    data.to_csv(index=False).encode("utf-8"),
    "us_top_50_filtered.csv",
    "text/csv"
)

st.caption(
    "US Top 50 Playlist Analysis | Built with Python and Streamlit"
)
