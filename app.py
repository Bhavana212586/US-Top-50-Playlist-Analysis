
import streamlit as st
import pandas as pd
import plotly.express as px
from pathlib import Path

st.set_page_config(
    page_title="US Top 50 Analytics",
    page_icon="🎧",
    layout="wide"
)

P = "#895BC1"
COLORS = ["#B58AE8", P, "#D0B4F5", "#65418A", "#E2C8FF"]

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

    if not file:
        st.error("Dataset file not found.")
        st.stop()

    df = pd.read_csv(file)
    df.columns = df.columns.str.strip().str.lower()

    required = ["date", "position", "song", "artist"]
    if not all(c in df.columns for c in required):
        st.error("Required columns are missing.")
        st.stop()

    df["date"] = pd.to_datetime(
        df["date"], dayfirst=True, errors="coerce"
    )
    df["position"] = pd.to_numeric(
        df["position"], errors="coerce"
    )

    for c in ["popularity", "duration_ms"]:
        if c not in df:
            df[c] = pd.NA
        df[c] = pd.to_numeric(df[c], errors="coerce")

    for c in ["is_explicit", "album_type"]:
        if c not in df:
            df[c] = "Unknown"

    df = df.dropna(subset=required).drop_duplicates()
    df["duration_minutes"] = df["duration_ms"] / 60000
    return df


def show_chart(fig, height=400):
    fig.update_layout(
        height=height,
        plot_bgcolor="white",
        paper_bgcolor="white",
        colorway=COLORS,
        font=dict(color="#252033")
    )
    st.plotly_chart(fig, use_container_width=True)


df = load_data()

st.title("🎧 US Top 50 Playlist Analysis")
st.caption("Explore music trends, song rankings and artist performance.")

# FILTERS
st.sidebar.header("Dashboard Filters")

dates = st.sidebar.date_input(
    "Date Range",
    (df.date.min().date(), df.date.max().date())
)

artists = sorted(df.artist.dropna().unique())
chosen = st.sidebar.multiselect("Select Artists", artists)

data = df.copy()

if len(dates) == 2:
    data = data[data.date.dt.date.between(*dates)]

if chosen:
    data = data[data.artist.isin(chosen)]

if data.empty:
    st.warning("No records found.")
    st.stop()

# KPI CARDS
st.subheader("Dashboard Overview")

a, b, c, d = st.columns(4)

a.metric("Total Records", f"{len(data):,}")
b.metric("Unique Songs", data.song.nunique())
c.metric("Total Artists", data.artist.nunique())

avg = data.popularity.mean()
d.metric(
    "Average Popularity",
    f"{avg:.1f}" if pd.notna(avg) else "N/A"
)

# KEY INSIGHTS
st.subheader("Key Insights")

top_artist = data.artist.value_counts().idxmax()

longest = data.groupby(
    ["song", "artist"]
).date.nunique().idxmax()

pop = data.dropna(subset=["popularity"])

popular = (
    pop.groupby("artist").popularity.mean().idxmax()
    if not pop.empty else "Not available"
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
st.subheader("Monthly Ranking of Top 5 Songs")

monthly = data.copy()
monthly["Month"] = monthly.date.dt.to_period("M").astype(str)

top_songs = monthly.song.value_counts().head(5).index
monthly = monthly[monthly.song.isin(top_songs)]

trend = monthly.groupby(
    ["Month", "song"], as_index=False
).position.mean()

fig = px.bar(
    trend,
    x="position",
    y="Month",
    color="song",
    barmode="group",
    orientation="h",
    color_discrete_sequence=COLORS,
    title="Average Monthly Ranking of Top 5 Songs",
    labels={
        "position": "Average Position",
        "Month": "Month",
        "song": "Song"
    }
)

fig.update_xaxes(autorange="reversed")
fig.update_layout(legend_title_text="Song")
show_chart(fig, 550)

# TOP 10 ARTISTS
st.subheader("Top 10 Artists by Playlist Appearances")

top10 = df.artist.value_counts().head(10).reset_index()
top10.columns = ["Artist", "Appearances"]

fig = px.bar(
    top10,
    x="Appearances",
    y="Artist",
    orientation="h",
    text="Appearances",
    color_discrete_sequence=[P]
)

fig.update_traces(textposition="outside")
fig.update_layout(yaxis={"categoryorder": "total ascending"})
show_chart(fig, 450)

# ARTIST POPULARITY
st.subheader("Artist Popularity")

pop = df.dropna(subset=["popularity"])
pop = pop.groupby("artist", as_index=False).popularity.mean()
pop = pop.nlargest(10, "popularity")

if not pop.empty:
    fig = px.bar(
        pop,
        x="popularity",
        y="artist",
        orientation="h",
        text="popularity",
        color_discrete_sequence=[P]
    )
    fig.update_traces(
        texttemplate="%{text:.1f}",
        textposition="outside"
    )
    fig.update_layout(yaxis={"categoryorder": "total ascending"})
    show_chart(fig, 450)
else:
    st.info("Popularity information is unavailable.")

# LONGEST CHART PRESENCE
st.subheader("Longest Chart Presence")

days = data.groupby(["song", "artist"]).agg(
    Chart_Days=("date", "nunique"),
    Best_Position=("position", "min")
).reset_index().nlargest(10, "Chart_Days")

fig = px.bar(
    days,
    x="Chart_Days",
    y="song",
    orientation="h",
    color_discrete_sequence=[P],
    hover_data=["artist", "Best_Position"]
)

fig.update_layout(yaxis={"categoryorder": "total ascending"})
show_chart(fig, 450)

# TOP POPULAR SONGS
st.subheader("Top 10 Most Popular Songs")

songs = data.dropna(subset=["popularity"])
songs = songs.sort_values("popularity", ascending=False)
songs = songs.drop_duplicates("song").head(10)

if not songs.empty:
    fig = px.bar(
        songs,
        x="popularity",
        y="song",
        orientation="h",
        text="popularity",
        color_discrete_sequence=[P]
    )
    fig.update_traces(textposition="outside")
    fig.update_layout(yaxis={"categoryorder": "total ascending"})
    show_chart(fig, 450)
else:
    st.info("Song popularity data is unavailable.")

# SONG RANKING HISTORY
st.subheader("Song Ranking History")

song_list = data[["song", "artist"]].drop_duplicates()

options = {
    f"{r.song} - {r.artist}": (r.song, r.artist)
    for r in song_list.itertuples()
}

selected = st.selectbox("Choose a Song", list(options))
song, artist = options[selected]

history = data[
    (data.song == song) & (data.artist == artist)
].sort_values("date")

fig = px.bar(
    history,
    x="date",
    y="position",
    color_discrete_sequence=[P],
    title=f"Ranking History: {song}"
)

fig.update_yaxes(autorange="reversed")
show_chart(fig, 450)

# POPULARITY VS RANKING
st.subheader("Popularity vs Ranking")

compare = data.dropna(subset=["popularity", "position"])

if not compare.empty:
    fig = px.bar(
        compare.groupby("artist", as_index=False).popularity.mean(),
        x="artist",
        y="popularity",
        color_discrete_sequence=[P]
    )
    fig.update_layout(xaxis_tickangle=-45)
    show_chart(fig, 450)
else:
    st.info("Not enough data for comparison.")

# EXPLICIT CONTENT
st.subheader("Explicit Content Analysis")

explicit = data.is_explicit.astype(str).str.lower()

explicit = explicit.map({
    "true": "Explicit",
    "1": "Explicit",
    "yes": "Explicit",
    "false": "Non-Explicit",
    "0": "Non-Explicit",
    "no": "Non-Explicit"
}).fillna("Unknown")

counts = explicit.value_counts()

fig = px.bar(
    x=counts.index,
    y=counts.values,
    color_discrete_sequence=[P],
    labels={"x": "Content Type", "y": "Number of Songs"}
)

show_chart(fig)

# ALBUM TYPE
st.subheader("Album Type Analysis")

album = data.album_type.fillna("Unknown").value_counts()

fig = px.bar(
    x=album.index,
    y=album.values,
    color_discrete_sequence=[P],
    labels={"x": "Album Type", "y": "Songs"}
)

show_chart(fig)

# SONG DURATION
st.subheader("Song Duration Analysis")

duration = data[data.duration_minutes > 0].copy()

if not duration.empty:
    duration["Duration Range"] = pd.cut(
        duration.duration_minutes,
        bins=[0, 2, 3, 4, 5, float("inf")],
        labels=["Under 2", "2–3", "3–4", "4–5", "Above 5"]
    )

    duration_count = (
        duration["Duration Range"]
        .value_counts()
        .sort_index()
        .reset_index()
    )

    duration_count.columns = ["Duration Range", "Songs"]

    fig = px.bar(
        duration_count,
        x="Duration Range",
        y="Songs",
        text="Songs",
        color_discrete_sequence=[P],
        title="Song Duration Distribution"
    )

    fig.update_traces(textposition="outside")
    show_chart(fig)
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

st.caption("US Top 50 Playlist Analysis | Python and Streamlit")
