
import streamlit as st
import pandas as pd
import plotly.express as px
from pathlib import Path

st.set_page_config(page_title="US Top 50 Analytics",
                   page_icon="🎧", layout="wide")

P = "#895BC1"
COLORS = ["#B58AE8", P, "#D0B4F5", "#65418A", "#E2C8FF"]

st.markdown("""
<style>
.stApp {background:#000000; color:white;}
[data-testid="stSidebar"] {background:#f2eafa;}
[data-testid="stMetric"] {
    background:#21182D;
    color:white;
    padding:15px;
    border-radius:10px;
}
h1,h2,h3 {color:#B58AE8;}
</style>
""", unsafe_allow_html=True)


# LOAD DATA
@st.cache_data
def load_data():
    files = ["Atlantic_United_States.csv",
             "Atlantic_United_States (1).csv"]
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
        df["date"], dayfirst=True, errors="coerce")
    df["position"] = pd.to_numeric(
        df["position"], errors="coerce")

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


# CHART DESIGN
def show_chart(fig, height=420):
    fig.update_layout(
        height=height,
        plot_bgcolor="white",
        paper_bgcolor="white",
        font=dict(color="#333333"),
        margin=dict(l=30, r=30, t=60, b=30)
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
d.metric("Average Popularity",
         f"{avg:.1f}" if pd.notna(avg) else "N/A")


# KEY INSIGHTS
st.subheader("Key Insights")

top_artist = data.artist.value_counts().idxmax()
longest = data.groupby(["song", "artist"]).date.nunique().idxmax()

pop = data.dropna(subset=["popularity"])
popular = (pop.groupby("artist").popularity.mean().idxmax()
           if not pop.empty else "Not available")

x, y, z = st.columns(3)
x.info(f"Most appearances: {top_artist}")
y.info(f"Longest chart presence: {longest[0]}")
z.info(f"Highest popularity: {popular}")


# SELECTED ARTIST SONGS
st.subheader("Selected Artist Songs")

st.dataframe(
    data[["date", "song", "artist", "position", "popularity"]].head(100),
    use_container_width=True
)


# 1. MONTHLY RANKING HEATMAP
st.subheader("Monthly Ranking Trends")

top_songs = data.groupby(
    ["song", "artist"]
).size().nlargest(5).reset_index()[["song", "artist"]]

monthly = data.merge(top_songs, on=["song", "artist"])
monthly["Month"] = monthly.date.dt.to_period("M").astype(str)
monthly["Song"] = monthly.song + " - " + monthly.artist

trend = monthly.groupby(
    ["Month", "Song"], as_index=False
).position.mean()

heat = trend.pivot(
    index="Song", columns="Month", values="position"
)

fig = px.imshow(
    heat,
    color_continuous_scale="Purples",
    aspect="auto",
    labels=dict(x="Month", y="Song", color="Position"),
    title="Monthly Ranking Heatmap of Top 5 Songs"
)
show_chart(fig, 450)


# 2. TOP 10 ARTISTS - TREEMAP
st.subheader("Top 10 Artists by Playlist Appearances")

top10 = df.artist.value_counts().head(10)
top10 = top10.rename_axis("Artist").reset_index(name="Appearances")

fig = px.treemap(
    top10,
    path=["Artist"],
    values="Appearances",
    color="Appearances",
    color_continuous_scale="Purples",
    title="Artist Playlist Appearances"
)
show_chart(fig, 450)


# 3. ARTIST POPULARITY - BUBBLE CHART
st.subheader("Artist Popularity")

pop = df.dropna(subset=["popularity"])
pop = pop.groupby("artist", as_index=False).agg(
    Popularity=("popularity", "mean"),
    Songs=("song", "nunique")
).nlargest(10, "Popularity")

if not pop.empty:
    fig = px.scatter(
        pop,
        x="artist",
        y="Popularity",
        size="Songs",
        color="Popularity",
        hover_name="artist",
        color_continuous_scale="Purples",
        title="Artist Popularity and Song Count"
    )
    show_chart(fig, 450)
else:
    st.info("Popularity information is unavailable.")


# 4. LONGEST CHART PRESENCE
st.subheader("Longest Chart Presence")

days = data.groupby(["song", "artist"]).agg(
    Chart_Days=("date", "nunique"),
    Best_Position=("position", "min")
).reset_index().nlargest(10, "Chart_Days")

st.dataframe(days, use_container_width=True)


# 5. TOP POPULAR SONGS - HORIZONTAL BAR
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
        text="popularity",
        color="popularity",
        color_continuous_scale="Purples",
        title="Top 10 Popular Songs"
    )
    fig.update_traces(textposition="outside")
    fig.update_layout(yaxis={"categoryorder": "total ascending"})
    show_chart(fig, 450)
else:
    st.info("Song popularity data is unavailable.")


# 6. SONG RANKING HISTORY - AREA CHART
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

fig = px.area(
    history,
    x="date",
    y="position",
    title=f"Ranking History: {song}",
    markers=True,
    color_discrete_sequence=[P]
)
fig.update_yaxes(autorange="reversed")
show_chart(fig, 450)


# 7. POPULARITY VS RANKING - DENSITY HEATMAP
st.subheader("Popularity vs Ranking")

compare = data.dropna(subset=["popularity", "position"])

if not compare.empty:
    fig = px.density_heatmap(
        compare,
        x="popularity",
        y="position",
        nbinsx=20,
        nbinsy=20,
        color_continuous_scale="Purples",
        title="Popularity and Ranking Distribution"
    )
    fig.update_yaxes(autorange="reversed")
    show_chart(fig, 450)
else:
    st.info("Not enough data for comparison.")


# 8. EXPLICIT CONTENT - DONUT CHART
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

fig = px.pie(
    names=counts.index,
    values=counts.values,
    hole=0.55,
    color_discrete_sequence=COLORS,
    title="Explicit and Non-Explicit Songs"
)
show_chart(fig)


# 9. ALBUM TYPE - PIE CHART
st.subheader("Album Type Analysis")

album = data.album_type.fillna("Unknown").value_counts()

fig = px.pie(
    names=album.index,
    values=album.values,
    color_discrete_sequence=COLORS,
    title="Distribution of Album Types"
)
show_chart(fig)


# 10. SONG DURATION - BOX PLOT
st.subheader("Song Duration Analysis")

duration = data[data.duration_minutes > 0]

if not duration.empty:
    fig = px.box(
        duration,
        y="duration_minutes",
        points="outliers",
        color_discrete_sequence=[P],
        title="Song Duration Distribution"
    )
    fig.update_layout(yaxis_title="Duration (Minutes)")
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
