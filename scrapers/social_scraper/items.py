import scrapy


class InstagramPostItem(scrapy.Item):
    platform = scrapy.Field()
    profile_url = scrapy.Field()
    profile_name = scrapy.Field()
    post_id = scrapy.Field()
    post_url = scrapy.Field()
    published_at = scrapy.Field()
    text = scrapy.Field()
    likes = scrapy.Field()
    comments = scrapy.Field()
    content_type = scrapy.Field()
    media_urls = scrapy.Field()
