import scrapy
from loguru import logger
import re


class SeriesSpider(scrapy.Spider):
    name = "series"

    SCRAPE_SECTIONS = [
        "Business, industry and trade",
        "Economy",
        "Employment and labour market",
    ]

    start_urls = [
        "https://www.ons.gov.uk/economy/nationalaccounts/datalist?filter=datasets",
    ]

    def parse(self, response):

        scrape_sections = [
            re.sub(r"[^a-zA-Z]", "", s.lower()) for s in self.SCRAPE_SECTIONS
        ]

        # Get all second-level entries from the navigation
        navbar_links = response.css("div.primary-nav a::attr(href)").getall()

        relevant_links = [
            link
            for link in navbar_links
            if any(s in link for s in scrape_sections) and link.count("/") == 2
        ]

        logger.info(f"Identified {len(relevant_links)} sections to scrape.")

        for link in relevant_links:
            yield response.follow(
                link + "/datalist?filter=datasets",
                callback=self.parse_section,
                meta={"section_path": link},
            )

    def parse_section(self, response):
        section_path = response.meta.get("section_path")
        logger.info(f"Parsing datalist for {section_path}")
        for series in response.css("li.search__results__item"):
            dataset_id = series.css(
                ".ons-document-list__item-attribute:contains('Dataset ID')"
                " span:nth-child(2)::text",
            ).get()

            title = series.css("a::attr(data-gtm-search-result-title)").get()

            if dataset_id:
                logger.info(
                    f"Identified dataset {dataset_id} from search results. Following up.",
                )
                # append /current to the href for all releases
                href = series.css("a::attr(href)").get() + "/current"
                yield response.follow(
                    href,
                    callback=self.parse_dataset,
                    meta={"section_path": section_path},
                )

            if "revisions" in title.lower():
                logger.info(
                    f"Identified revisions from search results: {title}. Following up.",
                )
                # append /current to the href for all releases
                href = series.css("a::attr(href)").get()
                yield response.follow(
                    href,
                    callback=self.parse_triangles,
                    meta={"section_path": section_path},
                )

        yield from response.follow_all(
            css="ul.ons-pagination__items a",
            callback=self.parse_section,
            meta={"section_path": section_path},
        )

    def parse_dataset(self, response):

        section_path = response.meta.get("section_path")

        dataset_id = response.css("p:contains('Dataset ID')::text").getall()[1].strip()
        revisions = response.css("tbody tr")
        logger.info(
            f"Parsing dataset for {dataset_id}. Downloading {len(revisions)} revisions."
        )
        for rev in revisions:
            xlsx_file = rev.css('a[title="Download as xlsx"]::attr(href)').get()
            yield {
                "section_path": section_path,
                "dataset_id": dataset_id,
                "file_urls": [response.urljoin(xlsx_file)],
                "reason": rev.css("td:nth-child(2)::text").get(default="").strip(),
                "release_date": rev.css("td:nth-child(3)::text")
                .get(default="")
                .strip(),
            }

    def parse_triangles(self, response):

        section_path = response.meta.get("section_path")

        title = response.css("h1.page-intro__title::text").getall()[-1]

        logger.info(f"Parsing revisions for {response.url}. Identified {title=}")

        title = re.sub(r"[^\s[a-zA-Z]", "", title.lower())
        title = re.sub(r"\s+", "_", title.strip())

        current_edition_box = response.css(".js-show-hide__content")

        if current_edition_box is not None:
            logger.info(f"Found current edition: {current_edition_box is not None}")
            download_link = current_edition_box.css(
                'a[aria-label*="format"]::attr(href)'
            ).get()

        else:
            latest_version = response.css("div:contains('Latest version')")
            if latest_version is None:
                logger.info(f"Unable to find latest version for {title}. Skipping.")
                return
            logger.info("Found Latest Version")
            download_link = latest_version.css("a::attr(href)").get()

        logger.info(
            f"Parsing revisions for {title}. Downloading {download_link.split('.')[-1]} file"
        )

        yield {
            "section_path": section_path,
            "title": title,
            "file_urls": [response.urljoin(download_link)],
        }
