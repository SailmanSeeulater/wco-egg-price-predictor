type Props<T> = {
  legend: string;
  options: { label: string; value: T }[];
  value: T;
  onChange: (value: T) => void;
};

/** A row of options where one is always selected. */
export function Choice<T extends string | number>({ legend, options, value, onChange }: Props<T>) {
  return (
    <fieldset className="choice">
      <legend className="visually-hidden">{legend}</legend>
      {options.map((o) => (
        <button
          key={o.value}
          type="button"
          aria-pressed={value === o.value}
          onClick={() => onChange(o.value)}
        >
          {o.label}
        </button>
      ))}
    </fieldset>
  );
}
