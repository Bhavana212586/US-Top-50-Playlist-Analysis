
import streamlit as st
import pandas as pd
import plotly.express as px

st.set_page_config(page_title="US Top 50", page_icon="🎧", layout="wide")

# Theme
st.markdown("""
<style>
.stApp {background:#171020;color:white}
[data-testid="stSidebar"] {background:#241536}
.kpi {background:#493064;padding:15px;border-radius:10px;text-align:center}
</style>
""", unsafe_allow_html=True)

COLORS = ["#B58AE8", "#895BC1", "#D0B4F5", "#65418A"]

def style(fig):
    fig.update_layout(
        template="plotly_dark",
        paper_bgcolor="#171020",
        plot_bgcolor="#241536",
        colorway=COLORS,
        font_color="white"
    )
    return fig

# Load dataset
@st.cache_data
def load_data():
    df = pd.read_csv("Atlantic_United_States.csv")
    df.columns = df.columns.str.strip().str.lower()

    df["date"] = pd.to_datetime(df["date"], dayfirst=True, errors="coerce")
    df["position"] = pd.to_numeric(df["position"], errors="coerce")

    for col in ["popularity", "duration_ms"]:
        if col not in df.columns:
            df[col] = pd.NA
        df[col] = pd.to_numeric(df[col], errors="coerce")

    for col in ["is_explicit", "album_type"]:
        if col not in df.columns:
            df[col] = pd.NA

    df = df.dropna(subset=["date", "position"])
    df = df.drop_duplicates()
    df["duration_minutes"] = df["duration_ms"] / 60000

    return df

try:
    df = load_data()
except Exception as e:
    st.error(f"Dataset error: {e}")
    st.stop()

if df.empty:
    st.error("No valid data found.")
    st.stop()

# Sidebar filters
st.sidebar.title("🎧 Music Analytics")

dates = st.sidebar.date_input(
    "Select Date Range",
    value=(df.date.min().date(), df.date.max().date())
)

artists = st.sidebar.multiselect(
    "Select Artist", sorted(df.artist.dropna().unique())
)

filtered = df.copy()

if isinstance(dates, (tuple, list)):
    if len(dates) == 2:
        filtered = filtered[filtered.date.dt.date.between(dates[0], dates[1])]
    elif len(dates) == 1:
        filtered = filtered[filtered.date.dt.date == dates[0]]

if artists:
    filtered = filtered[filtered.artist.isin(artists)]

if filtered.empty:
    st.warning("No matching records.")
    st.stop()

# Heading
st.title("🎧 US TOP 50")
st.subheader("Music Analytics Dashboard")
st.write("Explore music trends, artist performance and chart rankings.")

# Overview
st.header("📊 Dashboard Overview")

cols = st.columns(4)
values = [
    ("Total Records", len(filtered)),
    ("Unique Songs", filtered.song.nunique()),
    ("Total Artists", filtered.artist.nunique()),
    ("Avg Popularity", round(filtered.popularity.mean(), 1))
]

for col, (name, value) in zip(cols, values):
    col.markdown(
        f'<div class="kpi"><h4>{name}</h4><h2>{value}</h2></div>',
        unsafe_allow_html=True
    )

# Key insights
st.header("💡 Key Insights")

cols = st.columns(3)
top_artist = filtered.artist.value_counts()
song_days = filtered.groupby(["song", "artist"]).date.nunique()
pop = filtered.groupby("artist").popularity.mean().dropna()

insights = [
    ("Most Listed Artist", top_artist.index[0] if len(top_artist) else "N/A"),
    ("Longest Chart Presence", song_days.idxmax()[0] if len(song_days) else "N/A"),
    ("Highest Popularity", pop.idxmax() if len(pop) else "N/A")
]

for col, (name, value) in zip(cols, insights):
    col.metric(name, value)

# Selected artist songs
st.header("🎤 Selected Artist Songs")

if artists:
    songs = filtered[["artist", "song", "position", "date"]]
    st.dataframe(songs.sort_values("position"), use_container_width=True)
else:
    st.info("Select an artist from the sidebar.")

# Monthly ranking
st.header("📊 Monthly Chart Ranking Trends")

monthly = filtered.copy()
monthly["Month"] = monthly.date.dt.strftime("%b %Y")

monthly = monthly.groupby(["Month", "artist"], sort=False).position.mean().reset_index()

fig = px.bar(
    monthly, x="Month", y="position",
    color="artist", barmode="group",
    title="Monthly Average Chart Position"
)
st.plotly_chart(style(fig), use_container_width=True)

# Song ranking movement
st.header("🔄 Song Ranking Changes")

songs = filtered[["song", "artist"]].drop_duplicates()
songs["label"] = songs.song + " - " + songs.artist

choice = st.selectbox("Choose a Song", songs.label)
song = songs[songs.label == choice].iloc[0]

trend = filtered[
    (filtered.song == song.song) &
    (filtered.artist == song.artist)
].sort_values("date")

fig = px.line(trend, x="date", y="position", markers=True)
fig.update_yaxes(autorange="reversed")
st.plotly_chart(style(fig), use_container_width=True)

# Top artists
st.header("🎵 Top 10 Artists")

top = filtered.artist.value_counts().head(10).reset_index()
top.columns = ["Artist", "Appearances"]

fig = px.bar(top, x="Appearances", y="Artist", orientation="h")
st.plotly_chart(style(fig), use_container_width=True)

# Longest chart presence
st.header("🏆 Longest Chart Presence")

longest = filtered.groupby(["song", "artist"]).agg(
    Chart_Days=("date", "nunique"),
    Best_Position=("position", "min")
).reset_index().sort_values("Chart_Days", ascending=False).head(10)

st.dataframe(longest, use_container_width=True)

fig = px.bar(longest, x="Chart_Days", y="song", color="artist",
             orientation="h")
st.plotly_chart(style(fig), use_container_width=True)

# Artist popularity
st.header("⭐ Artist Popularity")

popularity = filtered.groupby("artist").popularity.mean().dropna().nlargest(15).reset_index()

fig = px.bar(popularity, x="popularity", y="artist", orientation="h")
st.plotly_chart(style(fig), use_container_width=True)

# Explicit content
st.header("🔞 Explicit Content Analysis")

explicit = filtered.is_explicit.astype(str).str.lower().map({
    "true": "Explicit", "1": "Explicit", "yes": "Explicit",
    "false": "Non-Explicit", "0": "Non-Explicit", "no": "Non-Explicit"
}).fillna("Unknown")

counts = explicit.value_counts().reset_index()
counts.columns = ["Type", "Count"]

fig = px.pie(counts, names="Type", values="Count", hole=0.5)
st.plotly_chart(style(fig), use_container_width=True)

# Album type
st.header("💿 Album Type Analysis")

album = filtered.album_type.value_counts().reset_index()
album.columns = ["Album Type", "Count"]

fig = px.bar(album, x="Album Type", y="Count")
st.plotly_chart(style(fig), use_container_width=True)

# Song duration
st.header("⏱️ Song Duration Analysis")

duration = filtered.dropna(subset=["duration_minutes"])

fig = px.histogram(duration, x="duration_minutes", nbins=20)
st.plotly_chart(style(fig), use_container_width=True)

# Data validation
st.header("🔎 Data Validation")

st.write("Total clean records:", len(df))
st.write("Duplicate records removed:", "Yes")
st.write("Missing popularity values:", df.popularity.isna().sum())

# Complete dataset
st.header("📋 Complete Music Dataset")

st.dataframe(filtered, use_container_width=True)

st.download_button(
    "⬇️ Download Dataset",
    filtered.to_csv(index=False),
    "US_Top_50.csv",
    "text/csv"
)

st.markdown("---")
st.subheader("🎧 US TOP 50 | MUSIC ANALYTICS")
st.caption("Built with Python, Streamlit, Pandas and Plotly")
