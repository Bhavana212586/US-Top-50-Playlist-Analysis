import streamlit as st
import pandas as pd
import plotly.express as px
from pathlib import Path

st.set_page_config(page_title="US Top 50 | Music Analytics", page_icon="🎧", layout="wide")

st.markdown("""
<style>
.stApp,[data-testid="stHeader"]{background:#FFFFFF!important;color:#241536!important}
[data-testid="stSidebar"]{background:#241536!important}

/* Sidebar open and close buttons */
[data-testid="stSidebarCollapseButton"] button,
[data-testid="collapsedControl"] button{
    background-color:#FFFFFF!important;
    border:1px solid #B58AE8!important;
    color:#65418A!important;
    border-radius:6px!important;
}
[data-testid="stSidebarCollapseButton"] button svg,
[data-testid="collapsedControl"] button svg{
    color:#65418A!important;
    fill:#65418A!important;
    stroke:#65418A!important;
}
[data-testid="stSidebarCollapseButton"] button:hover,
[data-testid="collapsedControl"] button:hover{
    background-color:#E2C8FF!important;
}

[data-testid="stSidebar"] label,[data-testid="stSidebar"] p,[data-testid="stSidebar"] h1,[data-testid="stSidebar"] h2,[data-testid="stSidebar"] h3{color:white!important}
[data-testid="stSidebar"] [data-testid="stDateInput"] input{background:white!important;color:#321744!important;-webkit-text-fill-color:#321744!important;font-weight:600!important}
[data-testid="stSidebar"] [data-testid="stDateInput"] button{background:white!important;color:#321744!important}
[data-testid="stSidebar"] [data-baseweb="select"]>div{background:white!important;border-color:#B58AE8!important}
[data-testid="stSidebar"] [data-baseweb="select"] *,[data-testid="stSidebar"] [data-baseweb="select"] svg{color:#321744!important;fill:#321744!important}
[data-baseweb="popover"],[data-baseweb="popover"] [role="listbox"],[data-baseweb="popover"] [role="option"]{background:#35204C!important;color:white!important}
[data-baseweb="popover"] [role="option"]:hover{background:#65418A!important}
.kpi,.insight-card{background:linear-gradient(135deg,#35204C,#493064);border:1px solid #9470BC;border-radius:12px;padding:17px;text-align:center}
.kpi{min-height:105px}.kpi p{color:white!important;margin-bottom:5px}.kpi h2{color:#D0B4F5!important;margin:0}
.insight-card{min-height:158px;height:100%;text-align:left}
.insight-label{color:#E2C8FF!important;font-size:.88rem;font-weight:600;margin:0 0 12px}
.insight-value{color:white!important;font-size:clamp(1.15rem,2vw,1.75rem);font-weight:700;overflow-wrap:anywhere;margin:0 0 12px}
.insight-note{display:inline-block;color:white!important;background:#65418A;border:1px solid #B58AE8;border-radius:20px;padding:4px 10px;font-size:.78rem;font-weight:600}
.stButton button,.stDownloadButton button{background:#B58AE8!important;color:#241536!important;border:0!important;border-radius:8px!important;font-weight:bold!important}
[data-testid="stDataFrame"]{border:1px solid #9470BC;border-radius:10px}
.js-plotly-plot .plotly text{fill:#241536!important} hr{border-color:#76529B!important}
</style>
""", unsafe_allow_html=True)

COLORS = ["#B58AE8", "#895BC1", "#D0B4F5", "#65418A", "#E2C8FF"]

def style_chart(fig, height=420):
    fig.update_layout(template="plotly_white", paper_bgcolor="#FFFFFF", plot_bgcolor="#FFFFFF",
        font=dict(family="Arial", size=13, color="#241536"), colorway=COLORS, height=height,
        margin=dict(l=45, r=35, t=75, b=55),
        title=dict(x=.02, font=dict(size=19, color="#482765")),
        legend=dict(orientation="h", y=1.02, x=1, xanchor="right", bgcolor="rgba(0,0,0,0)"),
        hoverlabel=dict(bgcolor="#FFFFFF", bordercolor="#B58AE8", font=dict(color="#241536", size=13)),
        hovermode="closest")
    fig.update_xaxes(showgrid=False, zeroline=False, automargin=True,
                     title_font=dict(size=13, color="#65418A"), tickfont=dict(size=11, color="#241536"))
    fig.update_yaxes(showgrid=True, gridcolor="#E8E0F0", zeroline=False, automargin=True,
                     title_font=dict(size=13, color="#65418A"), tickfont=dict(size=11, color="#241536"))
    fig.update_traces(selector=dict(type="scatter", mode="lines+markers"),
        line=dict(width=3, color="#B58AE8"),
        marker=dict(size=7, color="#E2C8FF", line=dict(width=1, color="white")))
    return fig

@st.cache_data
def load_data():
    path = next((p for p in [Path("Atlantic_United_States.csv"),
                             Path("Atlantic_United_States (1).csv")] if p.exists()), None)
    if path is None:
        return None, "Dataset not found. Keep Atlantic_United_States.csv in the same folder as app.py."
    data = pd.read_csv(path)
    data.columns = data.columns.str.strip().str.lower()
    required = ["date", "position", "song", "artist"]
    missing = [c for c in required if c not in data.columns]
    if missing:
        return None, "Required columns missing: " + ", ".join(missing)
    original_rows = len(data)
    data["date"] = pd.to_datetime(data["date"], format="%d-%m-%Y", errors="coerce")
    bad_dates = data["date"].isna()
    data.loc[bad_dates, "date"] = pd.to_datetime(data.loc[bad_dates, "date"], errors="coerce")
    data["position"] = pd.to_numeric(data["position"], errors="coerce")
    for col in ["popularity", "duration_ms", "total_tracks"]:
        if col not in data:
            data[col] = pd.NA
        data[col] = pd.to_numeric(data[col], errors="coerce")
    for col in ["is_explicit", "album_type", "album_cover_url"]:
        if col not in data:
            data[col] = pd.NA
    data["song"] = data["song"].fillna("Unknown Song").astype(str)
    data["artist"] = data["artist"].fillna("Unknown Artist").astype(str)
    invalid = int(data[["date", "position"]].isna().any(axis=1).sum())
    data = data.dropna(subset=["date", "position"])
    duplicates = int(data.duplicated().sum())
    data = data.drop_duplicates().copy()
    data["duration_minutes"] = data["duration_ms"] / 60000
    return (data, original_rows, duplicates, invalid, str(path)), None

loaded, error = load_data()
if error:
    st.error(error)
    st.stop()

df, raw_rows, duplicate_count, invalid_count, dataset_name = loaded
if df.empty:
    st.error("No valid records found in the dataset.")
    st.stop()

st.sidebar.title("🎧 Music Analytics")
st.sidebar.markdown("### Dashboard Filters")

min_date, max_date = df.date.min().date(), df.date.max().date()
date_range = st.sidebar.date_input("📅 Select Date Range", (min_date, max_date),
                                   min_value=min_date, max_value=max_date)
selected_artists = st.sidebar.multiselect("🎤 Select Artist", sorted(df.artist.unique()),
                                          placeholder="Choose artist")

filtered = df.copy()
if isinstance(date_range, (tuple, list)) and len(date_range) == 2:
    filtered = filtered[filtered.date.dt.date.between(date_range[0], date_range[1])]
elif isinstance(date_range, (tuple, list)) and len(date_range) == 1:
    filtered = filtered[filtered.date.dt.date == date_range[0]]
if selected_artists:
    filtered = filtered[filtered.artist.isin(selected_artists)]
if filtered.empty:
    st.warning("No matching records. Please change your filters.")
    st.stop()

st.markdown("""<h1>🎧 US TOP 50</h1>
<h3 style="color:#D0B4F5!important;">Music Analytics Dashboard</h3>
<p>Explore music trends, artist performance and chart rankings.</p>""", unsafe_allow_html=True)

st.header("📊 Dashboard Overview")
metrics = [("Total Records", f"{len(filtered):,}"),
           ("Unique Songs", f"{filtered.song.nunique():,}"),
           ("Total Artists", f"{filtered.artist.nunique():,}"),
           ("Avg Popularity", f"{filtered.popularity.mean():.1f}" if filtered.popularity.notna().any() else "N/A")]
for col, (label, value) in zip(st.columns(4), metrics):
    col.markdown(f'<div class="kpi"><p>{label}</p><h2>{value}</h2></div>', unsafe_allow_html=True)

st.caption(f"Showing {len(filtered):,} cleaned records from {filtered.date.nunique():,} chart days. Filters apply to all sections below.")

st.header("💡 Key Insights")
appearances = filtered.artist.value_counts()
song_presence = filtered.groupby(["song", "artist"], as_index=False).agg(
    chart_days=("date", "nunique"), best_position=("position", "min"))
pop_artist = filtered.dropna(subset=["popularity"]).groupby("artist").popularity.mean().sort_values(ascending=False)
longest = song_presence.sort_values(["chart_days", "best_position"], ascending=[False, True])

insights = [
    ("Most Playlist Appearances", appearances.index[0] if not appearances.empty else "N/A",
     f"↑ {appearances.iloc[0]:,} records" if not appearances.empty else "No artist data"),
    ("Longest Chart Presence", longest.iloc[0]["song"] if not longest.empty else "N/A",
     f"↑ {int(longest.iloc[0]['chart_days'])} chart days" if not longest.empty else "No song data"),
    ("Highest Avg. Artist Popularity", pop_artist.index[0] if not pop_artist.empty else "N/A",
     f"↑ {pop_artist.iloc[0]:.1f} average" if not pop_artist.empty else "Popularity unavailable")]

for col, (label, value, note) in zip(st.columns(3), insights):
    col.markdown(f'<div class="insight-card"><p class="insight-label">{label}</p><p class="insight-value">{value}</p><span class="insight-note">{note}</span></div>', unsafe_allow_html=True)

st.header("🎤 Selected Artist Songs")
if selected_artists:
    songs = filtered[["artist", "song", "position", "date"]].drop_duplicates().sort_values(["artist", "position", "date"])
    songs["date"] = songs.date.dt.strftime("%Y-%m-%d")
    st.dataframe(songs, use_container_width=True, hide_index=True)
else:
    st.info("Select an artist from the sidebar to view their songs.")

st.header("📊 Monthly Chart Ranking Trends")
st.caption("Compare the average chart position of multiple artists month by month.")
monthly = filtered.groupby([pd.Grouper(key="date", freq="MS"), "artist"]).agg(
    Average_Position=("position", "mean"), Total_Records=("position", "count")).reset_index()
if not monthly.empty:
    monthly["Month"] = monthly.date.dt.strftime("%b %Y")
    fig = px.bar(monthly, x="Month", y="Average_Position", color="artist", barmode="group",
        text=monthly.Average_Position.round(1), hover_data=["Total_Records"],
        title="Artist-wise Monthly Average Chart Position",
        labels={"Month":"Month", "Average_Position":"Average Chart Position",
                "artist":"Artist", "Total_Records":"Total Song Records"},
        color_discrete_sequence=["#B58AE8", "#FF6384", "#36CFC9", "#FFC857",
                                 "#5DA9E9", "#A8D672", "#FF9966", "#C792EA"])
    fig.update_traces(textposition="outside", cliponaxis=False)
    fig.update_layout(bargap=.25, bargroupgap=.12, yaxis_rangemode="tozero", legend_title="Selected Artists")
    st.plotly_chart(style_chart(fig, 480), use_container_width=True)
else:
    st.info("No chart records available.")

st.header("🔄 Song Ranking Changes Over Time")
st.caption("Choose one song to see how its chart position changed. A lower number means a better rank.")
song_options = filtered[["song", "artist"]].drop_duplicates().sort_values(["song", "artist"])
song_options["label"] = song_options.song + " — " + song_options.artist
choice = st.selectbox("Choose a song to track", song_options.label.tolist(), key="ranking_song")
song_row = song_options[song_options.label == choice].iloc[0]
trend = filtered[(filtered.song == song_row.song) & (filtered.artist == song_row.artist)].sort_values("date")
fig = px.line(trend, x="date", y="position", markers=True, title=f"Ranking History: {song_row.song}",
              labels={"date":"Chart Date", "position":"Chart Position"}, hover_data=["artist"])
fig.update_yaxes(autorange="reversed", dtick=5)
fig.update_xaxes(tickformat="%b %Y", tickangle=-35, nticks=10)
st.plotly_chart(style_chart(fig), use_container_width=True)

change = int(trend.iloc[0].position - trend.iloc[-1].position)
if change > 0:
    st.success(f"This song improved by {change} position(s) between its first and latest displayed chart dates.")
elif change < 0:
    st.info(f"This song moved down by {abs(change)} position(s) between its first and latest displayed chart dates.")
else:
    st.info("This song has the same position on its first and latest displayed chart dates.")

st.header("🎵 Top 10 Artists by Playlist Appearances")
st.caption("Artists with the most chart entries in the filtered data.")
top = filtered.artist.value_counts().head(10).rename_axis("Artist").reset_index(name="Appearances")
fig = px.bar(top.sort_values("Appearances"), x="Appearances", y="Artist", orientation="h",
             text="Appearances", color="Artist", title="Artists with the Most Playlist Records",
             color_discrete_sequence=COLORS, labels={"Appearances":"Playlist Appearances"})
fig.update_traces(textposition="outside", cliponaxis=False)
st.plotly_chart(style_chart(fig, 470), use_container_width=True)

st.header("🏆 Songs with the Longest Chart Presence")
st.caption("Top 10 songs by number of distinct chart days.")
longest_songs = filtered.groupby(["song", "artist"], as_index=False).agg(
    **{"Chart Days":("date","nunique"), "Best Position":("position","min"),
       "Average Position":("position","mean")}).sort_values(
           ["Chart Days","Best Position"], ascending=[False,True]).head(10)
fig = px.bar(longest_songs.sort_values("Chart Days"), x="Chart Days", y="song",
             orientation="h", color="artist", hover_data=["Best Position","Average Position"],
             title="Top 10 Songs by Number of Distinct Chart Days",
             labels={"song":"Song","Chart Days":"Distinct Chart Days","artist":"Artist"})
st.plotly_chart(style_chart(fig, 470), use_container_width=True)
st.dataframe(longest_songs, use_container_width=True, hide_index=True)

st.header("⭐ Artist-wise Popularity Comparison")
st.caption("Compare the average popularity scores of artists. Higher values indicate higher average popularity.")
artist_pop = filtered.dropna(subset=["popularity"]).groupby("artist", as_index=False).agg(
    **{"Average Popularity":("popularity","mean"), "Songs/Records":("song","count"),
       "Unique Songs":("song","nunique")}).sort_values("Average Popularity", ascending=False).head(15)
if not artist_pop.empty:
    fig = px.bar(artist_pop.sort_values("Average Popularity"), x="Average Popularity", y="artist",
        orientation="h", color="Average Popularity", color_continuous_scale=["#65418A","#D0B4F5"],
        hover_data=["Songs/Records","Unique Songs"], title="Top 15 Artists by Average Song Popularity",
        labels={"artist":"Artist","Average Popularity":"Average Popularity"})
    fig.update_layout(showlegend=False, xaxis_range=[0,100])
    st.plotly_chart(style_chart(fig, 520), use_container_width=True)
    st.dataframe(artist_pop, use_container_width=True, hide_index=True)
else:
    st.info("Popularity data unavailable for the selected filters.")

st.header("🔞 Explicit Content Analysis")
st.caption("Compare explicit, non-explicit and unknown song records.")
explicit_map = {True:"Explicit", False:"Non-Explicit", "true":"Explicit", "false":"Non-Explicit",
                "1":"Explicit", "0":"Non-Explicit", "yes":"Explicit", "no":"Non-Explicit"}
explicit = filtered.is_explicit.map(lambda x: explicit_map.get(x, explicit_map.get(str(x).strip().lower(), "Unknown")))
counts = explicit.value_counts().rename_axis("Content Type").reset_index(name="Records")
fig = px.pie(counts, names="Content Type", values="Records", hole=.5,
             color_discrete_sequence=COLORS, title="Explicit vs Non-Explicit Records")
st.plotly_chart(style_chart(fig), use_container_width=True)

st.header("💿 Album Type Analysis")
st.caption("Records by album category, such as album, single or compilation.")
album = filtered.dropna(subset=["album_type"])
if not album.empty:
    counts = album.album_type.astype(str).value_counts().rename_axis("Album Type").reset_index(name="Count")
    fig = px.bar(counts, x="Album Type", y="Count", text="Count", color="Album Type",
                 color_discrete_sequence=COLORS, title="Records by Album Type")
    st.plotly_chart(style_chart(fig), use_container_width=True)
else:
    st.info("Album type data unavailable.")

st.header("⏱️ Song Duration Analysis")
st.caption("Number of song records within different duration ranges.")
duration = filtered.dropna(subset=["duration_minutes"])
if not duration.empty:
    fig = px.histogram(duration, x="duration_minutes", nbins=20,
        title="Distribution of Song Durations",
        labels={"duration_minutes":"Song Duration (Minutes)","count":"Number of Song Records"},
        color_discrete_sequence=["#B58AE8"])
    fig.update_layout(bargap=.08)
    st.plotly_chart(style_chart(fig, 450), use_container_width=True)
else:
    st.info("Song duration data unavailable.")

st.header("🔎 Data Validation")
with st.expander("View dataset quality checks"):
    quality = pd.DataFrame({"Check":["Rows in original CSV","Exact duplicate rows removed",
        "Invalid date/position rows removed","Clean records available","Unique songs",
        "Unique artists","Distinct chart days","Missing popularity values"],
        "Result":[raw_rows,duplicate_count,invalid_count,len(df),df.song.nunique(),
        df.artist.nunique(),df.date.nunique(),int(df.popularity.isna().sum())]})
    st.dataframe(quality, use_container_width=True, hide_index=True)
    st.caption(f"Dataset: {dataset_name}. Duplicate rows are removed before dashboard calculations.")

st.header("📋 Complete Music Dataset")
st.dataframe(filtered.sort_values(["date","position"], ascending=[False,True]),
             use_container_width=True, hide_index=True)
st.download_button("⬇️ Download Filtered Dataset", filtered.to_csv(index=False).encode("utf-8"),
                   file_name="US_Top_50_Filtered.csv", mime="text/csv")

st.markdown("---")
st.markdown("""<div style="text-align:center;padding:15px;">
<h3 style="color:#D0B4F5!important;">🎧 US TOP 50 | MUSIC ANALYTICS</h3>
<p>Built with Python • Streamlit • Pandas • Plotly</p></div>""", unsafe_allow_html=True)
