BOT_NAME = "social_scraper"

SPIDER_MODULES = ["social_scraper.spiders"]
NEWSPIDER_MODULE = "social_scraper.spiders"

ROBOTSTXT_OBEY = False
FEED_EXPORT_ENCODING = "utf-8"
LOG_LEVEL = "INFO"
DOWNLOAD_DELAY = 1
CONCURRENT_REQUESTS = 4
TWISTED_REACTOR = "twisted.internet.asyncioreactor.AsyncioSelectorReactor"

DOWNLOAD_HANDLERS = {
    "http": "scrapy_playwright.handler.ScrapyPlaywrightDownloadHandler",
    "https": "scrapy_playwright.handler.ScrapyPlaywrightDownloadHandler",
}

PLAYWRIGHT_BROWSER_TYPE = "chromium"
PLAYWRIGHT_DEFAULT_NAVIGATION_TIMEOUT = 60000
PLAYWRIGHT_LAUNCH_OPTIONS = {
    "headless": True,
}
