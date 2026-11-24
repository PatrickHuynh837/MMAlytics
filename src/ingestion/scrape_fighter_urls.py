
import logging
import pandas as pd
import string
import time

from sqlalchemy import Table, MetaData
from sqlalchemy.dialects.postgresql import insert

from src.ingestion.helper_functions import (
    chunk_dataframe,
    get_soup_with_playwright
)


def scrape_fighter_urls():
    fighter_urls = []
    failed_letters = []

    max_retries = 3
    timeout = 60000

    for letter in string.ascii_lowercase:
        url = (
            "http://ufcstats.com/statistics/fighters"
            f"?char={letter}&page=all"
        )

        logging.info(f"Scraping fighters for letter: {letter}")

        for attempt in range(1, max_retries + 1):
            try:
                soup = get_soup_with_playwright(
                    url,
                    parser="lxml",
                    timeout=timeout,
                    selector="tr.b-statistics__table-row"
                )

                rows = [
                    row for row in soup.select(
                        "tr.b-statistics__table-row"
                    )
                    if row.select_one("a.b-link_style_black")
                ]

                for row in rows:
                    a_tag = row.select_one("a.b-link_style_black")

                    fighter_urls.append(
                        a_tag["href"].strip().rstrip("/")
                    )

                logging.info(
                    f"Successfully scraped letter {letter}: "
                    f"{len(rows)} fighters"
                )

                break

            except Exception as e:
                logging.warning(
                    f"Attempt {attempt}/{max_retries} failed "
                    f"for letter {letter}: {e}"
                )

                if attempt < max_retries:
                    time.sleep(2 * attempt)

                else:
                    logging.error(
                        f"Failed to scrape letter {letter} "
                        f"after {max_retries} attempts."
                    )

                    failed_letters.append(letter)

        # Small delay between letters to avoid rapid requests
        time.sleep(1)

    df = pd.DataFrame(
        fighter_urls,
        columns=["fighter_url"]
    )

    df["fighter_url"] = (
        df["fighter_url"]
        .astype(str)
        .str.strip()
        .str.rstrip("/")
    )

    df = df.drop_duplicates()

    logging.info(
        f"Scraped {len(df)} unique fighter URLs."
    )

    if failed_letters:
        logging.warning(
            f"Letters that failed completely: {failed_letters}"
        )

    return df


def insert_fighter_urls(fighter_urls_df, engine):
    if fighter_urls_df.empty:
        logging.info("No fighter URLs to insert.")
        return

    try:
        metadata = MetaData()

        table = Table(
            "fighter_urls",
            metadata,
            schema="raw",
            autoload_with=engine
        )

        total_inserted = 0

        with engine.begin() as conn:
            for chunk in chunk_dataframe(
                fighter_urls_df,
                size=1000
            ):
                stmt = insert(table).values(
                    chunk.to_dict(orient="records")
                ).on_conflict_do_nothing(
                    index_elements=["fighter_url"]
                )

                result = conn.execute(stmt)
                total_inserted += result.rowcount

        logging.info(
            f"Inserted {total_inserted} new fighter_urls."
        )

    except Exception as e:
        logging.error(
            f"Error inserting fighter urls: {e}"
        )
        raise
