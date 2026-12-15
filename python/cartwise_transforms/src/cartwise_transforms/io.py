"""Readers. Kept apart from the transformations so tests never touch files."""

from pyspark.sql import DataFrame, SparkSession

from cartwise_transforms import schemas


def read_csv(spark: SparkSession, path: str, schema) -> DataFrame:
    return spark.read.option("header", True).schema(schema).csv(path)


def read_events(spark: SparkSession, path: str) -> DataFrame:
    return (
        spark.read.schema(schemas.EVENTS)
        .option("mode", "PERMISSIVE")
        .option("columnNameOfCorruptRecord", "_corrupt_record")
        .json(path)
        .cache()  # needed before filtering on _corrupt_record alone
    )
