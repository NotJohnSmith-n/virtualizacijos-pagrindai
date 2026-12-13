from Getting_source_of_truth import deliver_sources, deliver_tags, deliver_languages, deliver_mangas
from Uploading_from_mangadex import deliver_manga_sources
from Downloading_chapters import deliver_covers, deliver_chapters
from Database_creation import Base, engine


def updating_database():
    Base.metadata.create_all(engine)
    # Žinynai
    deliver_sources()
    deliver_tags()
    deliver_languages()
    # AniList: mangos, pavadinimai, žanrai/žymos
    deliver_mangas()
    # MangaDex: ID susiejimas, viršeliai ir keli skyriai
    deliver_manga_sources()
    deliver_covers()
    deliver_chapters()


if __name__ == "__main__":
    updating_database()
