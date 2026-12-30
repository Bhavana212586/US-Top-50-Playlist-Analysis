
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
.stApp {
    background-color: white;
    color: #252033;
}
[data-testid="stSidebar"] {
    background-color: #f2eafa;
}
[data-testid="stMetric"] {
    background-color: #f4edfc;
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
        df["date"], errors="coerce"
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


def show_chart(fig, height=450):
    fig.update_layout(
        height=height,
        plot_bgcolor="white",
        paper_bgcolor="white",
        font_color="#333333",
        colorway=COLORS,
        margin=dict(l=40, r=40, t=65, b=40)
    )
    st.plotly_chart(fig, use_container_width=True)


df = load_data()

st.title("🎧 US Top 50 Playlist Analysis")
st.caption("Explore music trends, song rankings and artist performance.")

# 1. FILTERS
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

# 2. KPI CARDS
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

# 3. KEY INSIGHTS
st.subheader("Key Insights")

top_artist = data.artist.value_counts().idxmax()

longest = (
    data.groupby(["song", "artist"])
    .date.nunique()
    .idxmax()
)

pop = data.dropna(subset=["popularity"])

popular = (
    pop.groupby("artist").popularity.mean().idxmax()
    if not pop.empty else "Not available"
)

x, y, z = st.columns(3)

x.info(f"Most appearances: {top_artist}")
y.info(f"Longest chart presence: {longest[0]}")
z.info(f"Highest popularity: {popular}")

# 4. SELECTED ARTIST SONGS
st.subheader("Selected Artist Songs")

st.dataframe(
    data[
        ["date", "song", "artist", "position", "popularity"]
    ].head(100),
    use_container_width=True
)

# 5. MONTHLY RANKING TRENDS
st.subheader("Monthly Ranking Trends of Top 5 Songs")

monthly = data.copy()
monthly["Month"] = monthly.date.dt.to_period("M").astype(str)

top_songs = (
    monthly.groupby(["song", "artist"])
    .size()
    .nlargest(5)
    .reset_index()[["song", "artist"]]
)

monthly_top = monthly.merge(
    top_songs,
    on=["song", "artist"]
)

trend = (
    monthly_top.groupby(
        ["Month", "song", "artist"],
        as_index=False
    ).position.mean()
)

trend["Song"] = trend["song"] + " - " + trend["artist"]

fig = px.bar(
    trend,
    x="Month",
    y="position",
    color="Song",
    barmode="group",
    title="Monthly Ranking of Top 5 Songs",
    color_discrete_sequence=COLORS
)

fig.update_yaxes(autorange="reversed")

fig.update_layout(
    xaxis_title="Month",
    yaxis_title="Average Position",
    bargap=0.35,
    bargroupgap=0.15,
    legend_title="Song"
)

show_chart(fig, 550)

# 6. TOP 10 ARTISTS
st.subheader("Artists with the Most Playlist Records")

top10 = (
    df.artist.value_counts()
    .head(10)
    .reset_index()
)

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

fig.update_layout(
    yaxis={"categoryorder": "total ascending"},
    xaxis_title="Playlist Appearances",
    yaxis_title="Artist"
)

show_chart(fig, 500)

# 7. ARTIST POPULARITY
st.subheader("Average Song Popularity by Artist")

artist_pop = (
    df.dropna(subset=["popularity"])
    .groupby("artist", as_index=False)
    .popularity.mean()
    .nlargest(10, "popularity")
    .sort_values("popularity")
)

if not artist_pop.empty:
    fig = px.bar(
        artist_pop,
        x="popularity",
        y="artist",
        orientation="h",
        text="popularity",
        color_discrete_sequence=COLORS
    )

    fig.update_traces(
        texttemplate="%{text:.1f}",
        textposition="outside"
    )

    fig.update_layout(
        xaxis_title="Average Popularity Score",
        yaxis_title="Artist",
        showlegend=False
    )

    show_chart(fig, 520)
else:
    st.info("Popularity information is unavailable.")

# 8. LONGEST CHART PRESENCE
st.subheader("Top 10 Songs by Chart Days")

days = (
    data.groupby(["song", "artist"])
    .agg(
        Chart_Days=("date", "nunique"),
        Best_Position=("position", "min")
    )
    .reset_index()
    .nlargest(10, "Chart_Days")
)

days["Song"] = days["song"] + " - " + days["artist"]

fig = px.bar(
    days,
    x="Chart_Days",
    y="Song",
    orientation="h",
    text="Chart_Days",
    color_discrete_sequence=[P]
)

fig.update_traces(textposition="outside")

fig.update_layout(
    yaxis={"categoryorder": "total ascending"},
    xaxis_title="Distinct Chart Days",
    yaxis_title="Song"
)

show_chart(fig, 500)

# 9. TOP POPULAR SONGS
st.subheader("Top 10 Most Popular Songs")

songs = (
    data.dropna(subset=["popularity"])
    .sort_values("popularity", ascending=False)
    .drop_duplicates("song")
    .head(10)
)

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

    fig.update_layout(
        yaxis={"categoryorder": "total ascending"},
        xaxis_title="Popularity",
        yaxis_title="Song"
    )

    show_chart(fig, 500)
else:
    st.info("Song popularity data is unavailable.")

# 10. SONG RANKING HISTORY
st.subheader("Song Ranking History")

song_list = data[["song", "artist"]].drop_duplicates()

options = {
    f"{r.song} - {r.artist}": (r.song, r.artist)
    for r in song_list.itertuples()
}

selected = st.selectbox("Choose a Song", list(options))

song, artist = options[selected]

history = data[
    (data.song == song) &
    (data.artist == artist)
].copy()

history["Month"] = history.date.dt.to_period("M").astype(str)

monthly_history = (
    history.groupby("Month", as_index=False)
    .position.mean()
)

fig = px.bar(
    monthly_history,
    x="Month",
    y="position",
    text="position",
    title=f"Monthly Ranking History: {song}",
    color_discrete_sequence=[P]
)

fig.update_traces(
    texttemplate="%{text:.1f}",
    textposition="outside"
)

fig.update_yaxes(autorange="reversed")

fig.update_layout(
    xaxis_title="Month",
    yaxis_title="Average Position",
    bargap=0.3,
    showlegend=False
)

show_chart(fig, 450)

# 11. POPULARITY VS RANKING
st.subheader("Popularity vs Ranking")

compare = data.dropna(
    subset=["popularity", "position"]
)

if not compare.empty:
    compare = compare.head(30)

    fig = px.bar(
        compare,
        x="song",
        y="popularity",
        color_discrete_sequence=[P]
    )

    fig.update_layout(
        xaxis_title="Song",
        yaxis_title="Popularity",
        xaxis_tickangle=-45
    )

    show_chart(fig, 500)
else:
    st.info("Not enough data for comparison.")

# 12. EXPLICIT CONTENT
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
    text=counts.values,
    color_discrete_sequence=[P]
)

fig.update_layout(
    xaxis_title="Content Type",
    yaxis_title="Number of Songs"
)

show_chart(fig)

# 13. ALBUM TYPE
st.subheader("Album Type Analysis")

album = data.album_type.fillna("Unknown").value_counts()

fig = px.bar(
    x=album.index,
    y=album.values,
    text=album.values,
    color_discrete_sequence=COLORS
)

fig.update_layout(
    xaxis_title="Album Type",
    yaxis_title="Number of Songs"
)

show_chart(fig)

# 14. SONG DURATION
st.subheader("Song Duration Analysis")

duration = data[data.duration_minutes > 0].copy()

if not duration.empty:
    duration["Duration Range"] = pd.cut(
        duration.duration_minutes,
        bins=[0, 2, 3, 4, 5, float("inf")],
        labels=[
            "Under 2",
            "2–3",
            "3–4",
            "4–5",
            "Above 5"
        ]
    )

    duration_count = (
        duration["Duration Range"]
        .value_counts()
        .sort_index()
    )

    fig = px.bar(
        x=duration_count.index.astype(str),
        y=duration_count.values,
        text=duration_count.values,
        color_discrete_sequence=[P],
        title="Song Duration Distribution"
    )

    fig.update_layout(
        xaxis_title="Duration Range (Minutes)",
        yaxis_title="Songs",
        bargap=0.2
    )

    show_chart(fig)
else:
    st.info("Song duration data is unavailable.")

# 15. COMPLETE DATASET
st.subheader("Complete Dataset")

st.dataframe(data, use_container_width=True)

# 16. DOWNLOAD DATASET
st.download_button(
    "Download Filtered Dataset",
    data.to_csv(index=False).encode("utf-8"),
    "us_top_50_filtered.csv",
    "text/csv"
)

st.caption("US Top 50 Playlist Analysis | Python and Streamlit")
