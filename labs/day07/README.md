# Day 7: Data modelling

*Week 2 · Foundations and Snowflake core · Day 7* · [Slides (PDF)](../../slides/week02/day07-data-modelling.pdf) · [Concept notes](../../notes/week02/day07-data-modelling.md)

Design the Cartwise star schema: grain first, then facts, dimensions and history.

## Objectives

- State the grain of a fact table in one sentence
- Separate facts from dimensions
- Choose SCD type 1 or type 2 for each attribute
- Map models to bronze, silver and gold layers
- Write a source-to-target mapping

## Lab: Design the Cartwise star schema

Time: about 2 hours.

1. Write the grain for fct_sales and fct_inventory_daily
2. List the dimensions and their attributes
3. Mark each customer and product attribute as SCD type 1 or type 2
4. Draw the model in draw.io or Erwin
5. Fill in the source-to-target mapping sheet (source column, rule, target column)
6. Commit the diagram and the sheet

### Done when

- [ ] Two facts and four dimensions
- [ ] Every attribute has an SCD type
- [ ] Mapping covers every fct_sales column

## Checkpoint: Reference decisions

| Attribute | SCD type | Reason |
| --- | --- | --- |
| customer.city | 2 | Regional reports must use the city at order time |
| customer.loyalty_tier | 2 | Tier analysis over time |
| customer.email | 1 | Only the latest is useful |
| product.unit_price | 2 | Margin over time needs the old price |
| product.category | 1 | Corrections, not history |

## Reference: today's demo (Model a question live)

```
Question : "Which stores sell most on weekends, by loyalty tier?"

Grain    : order line
Fact     : fct_sales (line_total)
Dims     : dim_store (city, format), dim_date (is_weekend), dim_customer (loyalty_tier)
History  : loyalty_tier is SCD2, so join on the tier valid at order time
```

## Code in this repo

- No code today: a design exercise. Commit your notes to `labs/day07/notes.md`.

Previous: [Day 6](../day06/README.md) · Next: [Day 8](../day08/README.md)
