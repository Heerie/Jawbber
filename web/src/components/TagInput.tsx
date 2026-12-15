import AddIcon from "@mui/icons-material/Add";
import Box from "@mui/material/Box";
import Chip from "@mui/material/Chip";
import InputBase from "@mui/material/InputBase";
import Stack from "@mui/material/Stack";
import Typography from "@mui/material/Typography";
import { useId, useRef, useState } from "react";

import { tone } from "../theme";

interface TagInputProps {
  label: string;
  values: string[];
  onChange: (values: string[]) => void;
  placeholder: string;
  /** Offered underneath, one click to add. */
  suggestions?: string[];
  helperText?: string;
  disabled?: boolean;
}

/** Tags typed one at a time: Enter adds one, Backspace removes the last. */
export function TagInput(props: TagInputProps) {
  const { label, values, onChange, placeholder, suggestions = [], helperText, disabled } = props;
  const [draft, setDraft] = useState("");
  const input = useRef<HTMLInputElement>(null);
  const id = useId();

  const has = (value: string) => values.some((v) => v.toLowerCase() === value.toLowerCase());
  const add = (text: string) => {
    const value = text.trim();
    if (value && !has(value)) onChange([...values, value]);
    setDraft("");
  };
  const offered = suggestions.filter((value) => !has(value));

  return (
    <Stack spacing={1}>
      <Typography component="label" htmlFor={id} variant="body2" color="textSecondary">
        {label}
      </Typography>
      <Box
        onClick={() => input.current?.focus()}
        sx={{
          display: "flex",
          flexWrap: "wrap",
          alignItems: "center",
          gap: 1,
          minHeight: 56,
          px: 1.5,
          py: 1,
          borderRadius: "12px",
          border: `1px solid ${tone.outline}`,
          cursor: "text",
          opacity: disabled ? 0.38 : 1,
          transition: "border-color 150ms, box-shadow 150ms",
          "&:focus-within": { borderColor: tone.primary, boxShadow: `inset 0 0 0 1px ${tone.primary}` },
        }}
      >
        {values.map((value) => (
          <Chip
            key={value}
            label={value}
            disabled={disabled}
            onDelete={() => onChange(values.filter((v) => v !== value))}
            sx={{ bgcolor: tone.surfaceHighest }}
          />
        ))}
        <InputBase
          id={id}
          inputRef={input}
          value={draft}
          disabled={disabled}
          placeholder={values.length ? "Add another" : placeholder}
          onChange={(event) => setDraft(event.target.value)}
          onBlur={() => add(draft)}
          onKeyDown={(event) => {
            if (event.key === "Enter") {
              event.preventDefault();
              add(draft);
            } else if (event.key === "Backspace" && !draft && values.length) {
              onChange(values.slice(0, -1));
            }
          }}
          sx={{ flex: 1, minWidth: 140, px: 0.5 }}
        />
      </Box>
      {(helperText || offered.length > 0) && (
        <Stack direction="row" sx={{ flexWrap: "wrap", gap: 1, alignItems: "center" }}>
          {helperText && (
            <Typography variant="caption" color="textSecondary" sx={{ mr: 0.5 }}>
              {helperText}
            </Typography>
          )}
          {!disabled &&
            offered.map((value) => (
              <Chip
                key={value}
                size="small"
                variant="outlined"
                icon={<AddIcon />}
                label={value}
                onClick={() => add(value)}
              />
            ))}
        </Stack>
      )}
    </Stack>
  );
}
