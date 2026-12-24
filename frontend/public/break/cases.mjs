export const cases = [
  {
    name: "Double Charge",
    slug: "charge",
    goal: 3,
    brief:
      "Count an order once if any payment has status “paid”. Make the patch report the wrong revenue.",
    tables: {
      orders: { id: null, amount: [100, 50, 25] },
      payments: { id: null, order_id: "orders", status: ["paid", "failed"] },
    },
    start: { orders: [[1, 100]], payments: [[1, 1, "failed"]] },
    sql: `SELECT COALESCE(SUM(o.amount), 0)
FROM orders AS o
JOIN payments AS p
  ON p.order_id = o.id
WHERE p.status = 'paid';`,
    hint: "Can two different payments point to the same order?",
    why: "The join repeats the order for every paid payment. Check whether one exists instead. SUM(DISTINCT amount) would lose separate orders with the same price.",
    want: ({ orders, payments }) =>
      sum(orders.filter(([id]) => payments.some(([, key, status]) => key === id && status === "paid"))),
    fixed: `SELECT COALESCE(SUM(amount), 0) FROM orders o
WHERE EXISTS (SELECT 1 FROM payments p
 WHERE p.order_id=o.id AND p.status='paid');`,
  },
  {
    name: "Missing Refund",
    slug: "refund",
    goal: 2,
    brief:
      "Total the orders without a matching refund. A refund with no order ID should leave every order untouched.",
    tables: { orders: { id: null, amount: [80, 40, 20] }, refunds: { id: null, order_id: "orders?" } },
    start: { orders: [[1, 80]], refunds: [[1, 1]] },
    sql: `SELECT COALESCE(SUM(amount), 0)
FROM orders
WHERE id NOT IN (
  SELECT order_id FROM refunds
);`,
    hint: "Try an unassigned refund. NULL means “unknown” in SQL.",
    why: "NOT IN cannot prove that a value differs from NULL. A correlated NOT EXISTS ignores unrelated refunds, including unassigned ones.",
    want: ({ orders, refunds }) => sum(orders.filter(([id]) => !refunds.some(([, key]) => key === id))),
    fixed: `SELECT COALESCE(SUM(amount),0) FROM orders o
WHERE NOT EXISTS (SELECT 1 FROM refunds r WHERE r.order_id=o.id);`,
  },
  {
    name: "Retry Storm",
    slug: "retry",
    goal: 2,
    brief:
      "Credit only the first delivery of each event, using the lowest ID. Later retries can change the amount. Make the balance wrong.",
    tables: { deliveries: { id: null, event: ["A", "B", "C"], amount: [60, 20, 90] } },
    start: {
      deliveries: [
        [1, "A", 60],
        [2, "B", 60],
      ],
    },
    sql: `SELECT COALESCE(SUM(amount), 0)
FROM (
  SELECT DISTINCT event, amount
  FROM deliveries
);`,
    hint: "Use the same event key twice. What happens when the payload changes?",
    why: "DISTINCT compares the entire pair. A different amount slips through for the same event. Keep only the first delivery by ID for each key.",
    want: ({ deliveries }) =>
      sum(deliveries.filter(([, key], i) => deliveries.findIndex(([, k]) => key === k) === i)),
    fixed: `SELECT COALESCE(SUM(amount), 0) FROM deliveries
WHERE id IN (SELECT MIN(id) FROM deliveries GROUP BY event);`,
  },
];
const sum = (rows) => rows.reduce((s, r) => s + r.at(-1), 0);
export const size = (data) => Object.values(data).flat().length;
export function fixtures(index, count) {
  let seed = 7801 + index;
  const pick = (n) => (seed = (seed * 16807) % 2147483647) % n;
  return Array.from({ length: count }, () => {
    const data = {};
    for (const [table, columns] of Object.entries(cases[index].tables)) {
      const length = pick(7);
      data[table] = Array.from({ length }, (_, i) =>
        Object.values(columns).map((type) => {
          if (type === null) return i + 1;
          if (Array.isArray(type)) return type[pick(type.length)];
          return type.endsWith("?") && !pick(3) ? null : pick(data.orders.length) + 1;
        }),
      );
      if (table === "payments" && !data.orders.length) data.payments = [];
      if (table === "refunds" && !data.orders.length) data.refunds.forEach((r) => (r[1] = null));
    }
    return data;
  });
}
