# Day 30: Mapping data flows

*Week 6 · Azure Data Factory and Azure Functions · Day 30* · [Slides (PDF)](../../slides/week06/day30-mapping-data-flows.pdf) · [Concept notes](../../notes/week06/day30-mapping-data-flows.md)

Build an SCD2 product dimension visually, then compare it with dbt snapshots and Delta MERGE.

## Objectives

- Build and debug a mapping data flow
- Use derived column, join, lookup, conditional split and alter row
- Implement SCD2 in a data flow
- Handle schema drift
- Weigh data flow cost against other tools

## Lab: Graded lab 5

Time: about 2 hours.

1. Build df_dim_product with SCD2 on unit_price and category
2. Route negative prices to a reject file with a conditional split
3. Add the data flow to the metadata-driven framework as a step after bronze
4. Prove a new source loads by adding one control-table row
5. Prove a corrupt file is stopped by the Azure Function
6. Write a half-page comparison of the three SCD2 approaches

### Done when

- [ ] dim_product has history rows
- [ ] Rejects file holds 8 rows
- [ ] Framework and function checks pass

## Checkpoint: Graded lab 5 rubric

| Criterion | Points |
| --- | --- |
| New source loads with only a control-table insert | 30 |
| Corrupt file stopped by the function | 25 |
| SCD2 data flow correct, rejects routed | 25 |
| Comparison write-up | 10 |
| Committed through a pull request | 10 |

Total 100.

## Reference: today's demo (SCD2 in a data flow)

```
Run 1: products.csv                 -> 1,492 rows inserted (8 negative prices to reject)
Edit 3 prices in products.csv, run 2 -> 3 old rows closed, 3 new versions inserted

SELECT product_id, unit_price, valid_from, valid_to, is_current
FROM dim_product WHERE product_id = 'P00042' ORDER BY valid_from;
```

## Code in this repo

- [`adf/`](../../adf/)

## Quiz

Quiz 6 runs at the end of today: [`quizzes/quiz06.md`](../../quizzes/quiz06.md).

Previous: [Day 29](../day29/README.md) · Next: [Day 31](../day31/README.md)
