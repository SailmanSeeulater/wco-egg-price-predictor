type Cost = { id: string; label: string; unit: string; format?: "dollars" | "decimal" };

export type Product = {
  name: string;
  path: string;
  question: string;
  chartTitle: string;
  period: "month" | "week";
  /** Which forecast leads the page, counting from 0. */
  headline: number;
  /** Series ids match the ones pipeline.py saves. */
  costs: Cost[];
  costsNote: string;
  /** The cost drawn against the retail price, and what to call that view. */
  compare: { id: string; label: string; view: string };
  accuracyNote: string;
  source: string;
};

export const PRODUCTS = {
  eggs: {
    name: "Eggs",
    path: "/",
    question: "What will a dozen eggs cost?",
    chartTitle: "Price of a dozen eggs",
    period: "month",
    headline: 2,
    costs: [
      { id: "wholesale", label: "Wholesale eggs", unit: "index, Dec 1991 = 100" },
      { id: "corn", label: "Corn", unit: "$ per metric ton" },
      { id: "diesel", label: "Diesel", unit: "$ per gallon", format: "dollars" },
    ],
    costsNote:
      "The forecast uses the wholesale price. Corn (feed) and diesel (transport) made little difference in tests.",
    compare: { id: "wholesale", label: "Wholesale", view: "Against wholesale" },
    accuracyNote: "The biggest misses came in bird flu years, when supply dropped suddenly.",
    source:
      "Prices are US city averages for Grade A large eggs, from the Bureau of Labor Statistics via FRED.",
  },
  coffee: {
    name: "Coffee",
    path: "/coffee",
    question: "What will a pound of coffee cost?",
    chartTitle: "Price of a pound of ground coffee",
    period: "month",
    headline: 2,
    costs: [
      { id: "arabica", label: "Arabica beans", unit: "¢ per pound" },
      { id: "robusta", label: "Robusta beans", unit: "¢ per pound" },
      { id: "brl", label: "US dollar", unit: "in Brazilian reais", format: "decimal" },
    ],
    costsNote: "The forecast uses all three. Bean prices take months to reach the shelf.",
    compare: { id: "arabica", label: "Arabica beans", view: "Against beans" },
    accuracyNote:
      "These prices are worked out from the coffee price index, because the dollar price has gaps.",
    source:
      "Prices are US city averages for ground roast coffee, from the Bureau of Labor Statistics via FRED.",
  },
  gas: {
    name: "Gas",
    path: "/gas",
    question: "What will a gallon of gas cost?",
    chartTitle: "Price of a gallon of regular gas",
    period: "week",
    headline: 0,
    costs: [
      { id: "ny", label: "New York wholesale", unit: "$ per gallon", format: "dollars" },
      { id: "gulf", label: "Gulf Coast wholesale", unit: "$ per gallon", format: "dollars" },
      { id: "crude", label: "Crude oil", unit: "$ per gallon", format: "dollars" },
    ],
    costsNote: "The forecast uses all three.",
    compare: { id: "ny", label: "Wholesale", view: "Against wholesale" },
    accuracyNote: "",
    source:
      "Prices are US averages for regular gasoline, from the Energy Information Administration via FRED.",
  },
} satisfies Record<string, Product>;

export type ProductId = keyof typeof PRODUCTS;

export const isProduct = (id: string): id is ProductId => Object.hasOwn(PRODUCTS, id);
