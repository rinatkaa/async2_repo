import logging
import sys

etl_logger = logging.getLogger("ETL")
formatter = logging.Formatter('%(asctime)s | %(levelname)-5s | %(name)s | %(message)s')
stream_handler = logging.StreamHandler(sys.stdout)
etl_logger.setLevel(logging.DEBUG)
stream_handler.setFormatter(formatter)
stream_handler.setLevel(logging.DEBUG)
etl_logger.addHandler(stream_handler)
