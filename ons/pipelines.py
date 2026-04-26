# Define your item pipelines here
#
# Don't forget to add your pipeline to the ITEM_PIPELINES setting
# See: https://docs.scrapy.org/en/latest/topics/item-pipeline.html


# useful for handling different item types with a single interface
import dateparser
from scrapy.pipelines.files import FilesPipeline


class DatasetFilePipeline(FilesPipeline):
    def file_path(self, request, response=None, info=None, *, item=None):
        section_path = item.get("section_path", "").lower()
        if "dataset_id" in item:
            dataset_id = item.get("dataset_id", "").lower()
            release_date = dateparser.parse(item.get("release_date", "")).strftime(
                "%Y%m%d",
            )
            return f"{section_path}/datasets/{dataset_id}/{release_date}.xlsx"
        if "title" in item:
            title = item.get("title", "").lower()
            name = item.get("file_urls")[0].split("/")[-1]
            return f"{section_path}/triangles/{title}/{name}"

        return super().file_path(request, response, info, item=item)


class OnsPipeline:
    def process_item(self, item, spider):
        return item
