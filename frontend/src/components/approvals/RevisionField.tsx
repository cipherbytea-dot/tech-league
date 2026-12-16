import {
  INPUT_CLASS,
  LABEL_CLASS,
  SELECT_CLASS,
} from "@/components/new-project/fieldStyles";

interface RevisionTextFieldProps {
  id: string;
  label: string;
  value: string;
  onChange: (value: string) => void;
  type?: "number" | "text";
  min?: number;
  max?: number;
  step?: string;
}

export function RevisionTextField({
  id,
  label,
  value,
  onChange,
  type = "text",
  min,
  max,
  step,
}: RevisionTextFieldProps) {
  return (
    <div>
      <label className={LABEL_CLASS} htmlFor={id}>
        {label}
      </label>
      <input
        className={`${INPUT_CLASS} mt-1`}
        id={id}
        max={max}
        min={min}
        onChange={(event) => onChange(event.target.value)}
        step={step}
        type={type}
        value={value}
      />
    </div>
  );
}

interface RevisionSelectFieldProps {
  id: string;
  label: string;
  value: string;
  options: readonly { value: string; label: string }[];
  onChange: (value: string) => void;
}

export function RevisionSelectField({
  id,
  label,
  value,
  options,
  onChange,
}: RevisionSelectFieldProps) {
  return (
    <div>
      <label className={LABEL_CLASS} htmlFor={id}>
        {label}
      </label>
      <select
        className={`${SELECT_CLASS} mt-1`}
        id={id}
        onChange={(event) => onChange(event.target.value)}
        value={value}
      >
        {options.map((option) => (
          <option key={option.value} value={option.value}>
            {option.label}
          </option>
        ))}
      </select>
    </div>
  );
}
