
from pyspark.sql import SparkSession
from pyspark.sql.functions import col

spark = (
    SparkSession.builder
    .appName("FinancialMarketKafkaTest")
    .master("local[2]")
    .config(
        "spark.jars.packages",
        "org.apache.spark:spark-sql-kafka-0-10_2.13:4.1.2"
    )
    .config(
        "spark.jars.repositories",
        "https://repo.maven.apache.org/maven2"
    )
    .config(
    "spark.jars.ivySettings",
    "processing/common/ivysettings.xml"
)
    .getOrCreate()
)

try:
    print("Connecting Spark to Kafka...")

    market_data = (
        spark.read
        .format("kafka")
        .option("kafka.bootstrap.servers", "localhost:9092")
        .option("subscribe", "market-prices")
        .option("startingOffsets", "earliest")
        .option("endingOffsets", "latest")
        .load()
    )

    print("Kafka connection successful!")

    market_data.select(
        col("key").cast("string").alias("key"),
        col("value").cast("string").alias("value"),
        col("topic"),
        col("partition"),
        col("offset")
    ).show(5, truncate=False)

    print("Total records read:", market_data.count())

finally:
    spark.stop()
