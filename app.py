# 5. TOP 10 ARTISTS
st.subheader("Top 10 Artists by Playlist Appearances")

top10 = data.artist.value_counts().head(10).reset_index()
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
show_chart(fig)


# 6. ARTIST POPULARITY
st.subheader("Artist Popularity")

pop = data.dropna(subset=["popularity"])

pop = pop.groupby(
    "artist", as_index=False
).popularity.mean()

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
    show_chart(fig)
else:
    st.info("Popularity information is unavailable.")
