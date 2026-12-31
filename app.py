
import streamlit as st
import html
import pandas as pd
import plotly.express as px
from pathlib import Path

st.set_page_config(
    page_title="US Top 50 Playlist Analysis",
    page_icon="🎧",
    layout="wide"
)

# LIGHT COLOURS
COLORS = [
    "#B8D8F0", "#CDBBEA", "#BFE3D0", "#F5C6C6",
    "#F6D6A8", "#B9D9D2", "#E8C5D5", "#D6D9F5",
    "#C9E5B8", "#F2D0B8", "#C3D8E8", "#E4C9F2"
]

st.markdown("""
<style>
.stApp {
    background-color: white;
    color: #292638;
}
[data-testid="stSidebar"] {
    background-color: #F5F0FA;
}
[data-testid="stMetric"] {
    background-color: #F5F0FA;
    padding: 15px;
    border-radius: 10px;
}
h1, h2, h3 {
    color: #51416B;
}
</style>
""", unsafe_allow_html=True)


# LOAD DATA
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
        st.error("Required dataset columns are missing.")
        st.stop()

    df["date"] = pd.to_datetime(
        df["date"],
        errors="coerce",
        dayfirst=True
    )

    df["position"] = pd.to_numeric(
        df["position"],
        errors="coerce"
    )

    for col in ["popularity", "duration_ms"]:
        if col not in df.columns:
            df[col] = pd.NA

        df[col] = pd.to_numeric(
            df[col],
            errors="coerce"
        )

    for col in ["is_explicit", "album_type"]:
        if col not in df.columns:
            df[col] = "Unknown"

    df = df.dropna(
        subset=["date", "position", "song", "artist"]
    ).drop_duplicates()

    df["song"] = df["song"].astype(str)
    df["artist"] = df["artist"].astype(str)
    df["duration_minutes"] = df["duration_ms"] / 60000

    return df


# CHART DESIGN
def show_chart(fig, height=480):
    fig.update_layout(
        height=height,
        template="plotly_white",
        font=dict(color="#454052", size=12),
        plot_bgcolor="white",
        paper_bgcolor="white",
        margin=dict(l=65, r=130, t=75, b=65),
        legend=dict(
            title="Artist",
            orientation="v",
            yanchor="top",
            y=1,
            xanchor="left",
            x=1.02
        )
    )

    fig.update_xaxes(
        automargin=True,
        title_standoff=15
    )

    fig.update_yaxes(
        automargin=True,
        title_standoff=15
    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )


# LOAD DATA
df = load_data()

st.title("🎧 US Top 50 Playlist Analysis")
st.caption(
    "Explore song rankings, artist performance and music trends."
)


# SIDEBAR FILTERS
st.sidebar.header("Dashboard Filters")

if "start_date" not in st.session_state:
    st.session_state.start_date = df["date"].min().date()

if "end_date" not in st.session_state:
    st.session_state.end_date = df["date"].max().date()

if "selected_artists" not in st.session_state:
    st.session_state.selected_artists = []

with st.sidebar.form("filter_form"):

    start_date = st.date_input(
        "Start Date",
        value=st.session_state.start_date,
        min_value=df["date"].min().date(),
        max_value=df["date"].max().date()
    )

    end_date = st.date_input(
        "End Date",
        value=st.session_state.end_date,
        min_value=df["date"].min().date(),
        max_value=df["date"].max().date()
    )

    artists = sorted(df["artist"].unique())

    chosen = st.multiselect(
        "Select Artists",
        artists,
        default=st.session_state.selected_artists
    )

    apply_filters = st.form_submit_button(
        "Apply Filters",
        use_container_width=True
    )

if apply_filters:
    if start_date > end_date:
        st.sidebar.error(
            "Start date cannot be after end date."
        )
    else:
        st.session_state.start_date = start_date
        st.session_state.end_date = end_date
        st.session_state.selected_artists = chosen

data = df[
    df["date"].dt.date.between(
        st.session_state.start_date,
        st.session_state.end_date
    )
].copy()

if st.session_state.selected_artists:
    data = data[
        data["artist"].isin(
            st.session_state.selected_artists
        )
    ]

if data.empty:
    st.warning("No records found for the selected filters.")
    st.stop()


# ARTIST COLOURS
all_artists = sorted(data["artist"].unique())

artist_colors = {
    artist: COLORS[i % len(COLORS)]
    for i, artist in enumerate(all_artists)
}


# 1. DASHBOARD OVERVIEW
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


# 2. SELECTED ARTIST SONGS
st.subheader("Selected Artist Songs")

st.dataframe(
    data[
        ["date", "song", "artist", "position", "popularity"]
    ].sort_values("date", ascending=False).head(100),
    use_container_width=True
)


# 3. MONTHLY AVERAGE RANKING
st.subheader("Monthly Average Ranking by Artist")

monthly = data.copy()

monthly["Month"] = (
    monthly["date"].dt.to_period("M").astype(str)
)

trend = monthly.groupby(
    ["Month", "artist"],
    as_index=False
)["position"].mean()

fig = px.bar(
    trend,
    x="Month",
    y="position",
    color="artist",
    barmode="group",
    color_discrete_map=artist_colors,
    text_auto=".1f"
)

fig.update_yaxes(autorange="reversed")

fig.update_layout(
    xaxis_title="Month",
    yaxis_title="Average Ranking Position",
    legend_title="Artist"
)

show_chart(fig, 550)


# 4. TOP ARTISTS BY PLAYLIST APPEARANCES
st.subheader("Top Artists by Playlist Appearances")

top10 = (
    data["artist"]
    .value_counts()
    .head(10)
    .rename_axis("Artist")
    .reset_index(name="Appearances")
)

fig = px.bar(
    top10,
    x="Appearances",
    y="Artist",
    orientation="h",
    color="Artist",
    text="Appearances",
    color_discrete_map=artist_colors
)

fig.update_traces(
    textposition="outside",
    cliponaxis=False
)

fig.update_layout(
    yaxis={"categoryorder": "total ascending"},
    xaxis_title="Number of Playlist Appearances",
    yaxis_title="",
    showlegend=False
)

show_chart(fig, 500)


# 5. ARTIST POPULARITY
st.subheader("Artist Popularity")

pop = data.dropna(subset=["popularity"])

pop = pop.groupby(
    "artist",
    as_index=False
)["popularity"].mean()

pop = pop.nlargest(10, "popularity")

fig = px.bar(
    pop,
    x="popularity",
    y="artist",
    orientation="h",
    color="artist",
    text="popularity",
    color_discrete_map=artist_colors
)

fig.update_traces(
    texttemplate="%{text:.1f}",
    textposition="outside",
    cliponaxis=False
)

fig.update_layout(
    yaxis={"categoryorder": "total ascending"},
    xaxis_title="Average Popularity",
    yaxis_title="",
    showlegend=False
)

show_chart(fig, 500)


# 6. LONGEST CHART PRESENCE
st.subheader("Longest Chart Presence")

days = data.groupby(
    ["song", "artist"],
    as_index=False
).agg(
    Chart_Days=("date", "nunique")
)

days = days.nlargest(10, "Chart_Days")

days["Song & Artist"] = (
    days["song"] + " - " + days["artist"]
)

fig = px.bar(
    days,
    x="Chart_Days",
    y="Song & Artist",
    orientation="h",
    color="artist",
    text="Chart_Days",
    color_discrete_map=artist_colors
)

fig.update_traces(
    textposition="outside",
    cliponaxis=False
)

fig.update_layout(
    yaxis={"categoryorder": "total ascending"},
    xaxis_title="Number of Chart Days",
    yaxis_title="",
    legend_title="Artist"
)

show_chart(fig, 550)


# 7. TOP 10 MOST POPULAR SONGS
st.subheader("Top 10 Most Popular Songs")

songs = data.dropna(subset=["popularity"])

songs = (
    songs.groupby(
        ["song", "artist"],
        as_index=False
    )["popularity"].mean()
    .nlargest(10, "popularity")
)

songs["Song & Artist"] = (
    songs["song"] + " - " + songs["artist"]
)

fig = px.bar(
    songs,
    x="popularity",
    y="Song & Artist",
    orientation="h",
    color="artist",
    text="popularity",
    color_discrete_map=artist_colors
)

fig.update_traces(
    texttemplate="%{text:.1f}",
    textposition="outside",
    cliponaxis=False
)

fig.update_layout(
    yaxis={"categoryorder": "total ascending"},
    xaxis_title="Average Popularity",
    yaxis_title="",
    legend_title="Artist"
)

show_chart(fig, 550)


# 8. SONG RANKING HISTORY
st.subheader("Song Ranking History")

song_list = data[
    ["song", "artist"]
].drop_duplicates()

options = {
    f"{r.song} - {r.artist}": (r.song, r.artist)
    for r in song_list.itertuples()
}

selected = st.selectbox(
    "Choose a Song",
    list(options)
)

song, artist = options[selected]

history = data[
    (data["song"] == song) &
    (data["artist"] == artist)
].copy()

history["Month"] = (
    history["date"].dt.to_period("M").astype(str)
)

history = history.groupby(
    "Month",
    as_index=False
)["position"].mean()

fig = px.bar(
    history,
    x="Month",
    y="position",
    text_auto=".1f",
    color_discrete_sequence=["#B8D8F0"],
    title=f"Monthly Ranking History: {song}"
)

fig.update_yaxes(autorange="reversed")

fig.update_layout(
    xaxis_title="Month",
    yaxis_title="Average Ranking Position"
)

show_chart(fig)


# 9. AVERAGE RANKING OF TOP 5 SONGS
st.subheader("Average Ranking of Top 5 Songs")

top_songs = (
    data.groupby(["song", "artist"])
    .size()
    .nlargest(5)
    .reset_index()[["song", "artist"]]
)

monthly_top = data.merge(
    top_songs,
    on=["song", "artist"],
    how="inner"
)

monthly_top = monthly_top.groupby(
    ["song", "artist"],
    as_index=False
)["position"].mean()

monthly_top["Song & Artist"] = (
    monthly_top["song"] + " - " + monthly_top["artist"]
)

fig = px.bar(
    monthly_top,
    x="position",
    y="Song & Artist",
    orientation="h",
    color="artist",
    text="position",
    color_discrete_map=artist_colors
)

fig.update_traces(
    texttemplate="%{text:.1f}",
    textposition="outside",
    cliponaxis=False
)

fig.update_layout(
    yaxis={"categoryorder": "total ascending"},
    xaxis_title="Average Position",
    yaxis_title="",
    legend_title="Artist"
)

fig.update_xaxes(autorange="reversed")

show_chart(fig, 500)


# 10. POPULARITY VS RANKING
st.subheader("Popularity vs Ranking")

compare = data.dropna(
    subset=["popularity", "position"]
)

compare = compare.groupby(
    "artist",
    as_index=False
).agg(
    Average_Popularity=("popularity", "mean"),
    Average_Position=("position", "mean")
)

compare = compare.nlargest(10, "Average_Popularity")

compare = compare.melt(
    id_vars="artist",
    value_vars=[
        "Average_Popularity",
        "Average_Position"
    ],
    var_name="Metric",
    value_name="Average Value"
)

compare["Metric"] = compare["Metric"].map({
    "Average_Popularity": "Popularity",
    "Average_Position": "Ranking"
})

fig = px.bar(
    compare,
    x="artist",
    y="Average Value",
    color="Metric",
    barmode="group",
    text="Average Value",
    color_discrete_map={
        "Popularity": "#CDBBEA",
        "Ranking": "#B8D8F0"
    }
)

fig.update_traces(
    texttemplate="%{text:.1f}",
    textposition="outside",
    cliponaxis=False
)

fig.update_layout(
    xaxis_title="Artist",
    yaxis_title="Average Value",
    legend_title="Comparison",
    bargap=0.3,
    bargroupgap=0.12
)

show_chart(fig, 550)


# 11. EXPLICIT CONTENT ANALYSIS
st.subheader("Explicit Content Analysis")

explicit_data = data.copy()

explicit_data["Content Type"] = (
    explicit_data["is_explicit"]
    .astype(str)
    .str.lower()
    .map({
        "true": "Explicit",
        "1": "Explicit",
        "yes": "Explicit",
        "false": "Non-Explicit",
        "0": "Non-Explicit",
        "no": "Non-Explicit"
    })
    .fillna("Unknown")
)

explicit_count = (
    explicit_data.groupby(
        ["artist", "Content Type"]
    )
    .size()
    .reset_index(name="Number of Records")
)

fig = px.bar(
    explicit_count,
    x="Content Type",
    y="Number of Records",
    color="artist",
    barmode="group",
    text="Number of Records",
    color_discrete_map=artist_colors,
    title="Explicit Content Analysis by Artist"
)

fig.update_traces(
    textposition="outside",
    cliponaxis=False
)

fig.update_layout(
    xaxis_title="Content Type",
    yaxis_title="Number of Records",
    legend_title="Artist",
    bargap=0.25,
    bargroupgap=0.08
)

show_chart(fig, 550)


# 12. ALBUM TYPE ANALYSIS
st.subheader("Album Type Analysis")

album_data = data.copy()

album_data["Album Type"] = (
    album_data["album_type"]
    .fillna("Unknown")
    .astype(str)
)

album_count = (
    album_data.groupby(
        ["artist", "Album Type"]
    )
    .size()
    .reset_index(name="Number of Records")
)

fig = px.bar(
    album_count,
    x="Album Type",
    y="Number of Records",
    color="artist",
    barmode="group",
    text="Number of Records",
    color_discrete_map=artist_colors,
    title="Album Type Analysis by Artist"
)

fig.update_traces(
    textposition="outside",
    cliponaxis=False
)

fig.update_layout(
    xaxis_title="Album Type",
    yaxis_title="Number of Records",
    legend_title="Artist",
    bargap=0.25,
    bargroupgap=0.08
)

show_chart(fig, 550)


# 13. SONG DURATION ANALYSIS
st.subheader("Song Duration Analysis")

duration = data[
    data["duration_minutes"].notna() &
    (data["duration_minutes"] > 0)
].copy()

if not duration.empty:

    bins = [0, 2, 3, 4, 5, float("inf")]

    labels = [
        "Under 2 min",
        "2–3 min",
        "3–4 min",
        "4–5 min",
        "Above 5 min"
    ]

    duration["Duration Range"] = pd.cut(
        duration["duration_minutes"],
        bins=bins,
        labels=labels,
        right=False
    )

    duration_count = (
        duration["Duration Range"]
        .value_counts()
        .reindex(labels, fill_value=0)
        .rename_axis("Duration Range")
        .reset_index(name="Number of Records")
    )

    fig = px.bar(
        duration_count,
        x="Duration Range",
        y="Number of Records",
        color="Duration Range",
        text="Number of Records",
        color_discrete_sequence=COLORS
    )

    fig.update_traces(
        textposition="outside",
        cliponaxis=False
    )

    fig.update_layout(
        xaxis_title="Song Duration",
        yaxis_title="Number of Records",
        showlegend=False
    )

    show_chart(fig)

else:
    st.info("Song duration data is unavailable.")


# 14. COMPLETE DATASET
st.subheader("Complete Dataset")

st.dataframe(
    data,
    use_container_width=True
)


# 15. DOWNLOAD DATASET
st.download_button(
    "Download Filtered Dataset",
    data.to_csv(index=False).encode("utf-8"),
    "us_top_50_filtered.csv",
    "text/csv"
)


# 16. KEY INSIGHTS
st.subheader("Key Insights")

insight_top_artist = data["artist"].value_counts().idxmax()

insight_longest = data.groupby(
    ["song", "artist"]
)["date"].nunique().idxmax()

insight_pop_data = data.dropna(subset=["popularity"])

if not insight_pop_data.empty:
    insight_popularity = insight_pop_data.groupby(
        "artist"
    )["popularity"].mean()

    insight_popular_artist = insight_popularity.idxmax()
else:
    insight_popular_artist = "Not available"

insights = [
    f"Most appearances: {insight_top_artist}",
    f"Longest chart presence: {insight_longest[0]} - {insight_longest[1]}",
    f"Highest popularity: {insight_popular_artist}"
]

insight_cards = "".join(
    f'<div class="dashboard-card">{html.escape(item)}</div>'
    for item in insights
)

st.markdown(
    f"""
    <style>
    .dashboard-card {{
        background-color: #EEF4FF;
        color: #315B9B;
        padding: 20px 22px;
        border-radius: 12px;
        min-height: 82px;
        height: 100%;
        display: flex;
        align-items: center;
        font-size: 17px;
        line-height: 1.55;
        box-sizing: border-box;
        border: 1px solid #E5EDFC;
    }}

    .recommendation-card {{
        background-color: #EEF4FF;
        color: #315B9B;
        padding: 18px 22px;
        border-radius: 12px;
        min-height: 76px;
        height: 100%;
        font-size: 16px;
        line-height: 1.55;
        box-sizing: border-box;
        border: 1px solid #E5EDFC;
    }}
    </style>

    <div style="display:grid; grid-template-columns:repeat(3, minmax(0, 1fr)); gap:16px;">
        {insight_cards}
    </div>
    """,
    unsafe_allow_html=True
)


# 17. RECOMMENDATIONS
st.subheader("Recommendations")

recommendations = [
    "Monitor songs with high popularity to understand which tracks attract the most attention.",
    "Track artist appearances over time to identify consistently performing artists.",
    "Review song ranking history regularly to identify songs whose positions are improving or declining.",
    "Compare popularity and ranking together, remembering that a higher popularity score and a lower ranking number indicate better performance.",
    "Update the dataset regularly so the dashboard can show the latest playlist trends."
]

recommendation_cards = "".join(
    f'<div class="recommendation-card">{i}. {html.escape(item)}</div>'
    for i, item in enumerate(recommendations, start=1)
)

st.markdown(
    f"""
    <div style="display:grid; grid-template-columns:repeat(2, minmax(0, 1fr)); gap:16px;">
        {recommendation_cards}
    </div>
    """,
    unsafe_allow_html=True
)

st.caption(
    "US Top 50 Playlist Analysis | Python and Streamlit"
)
