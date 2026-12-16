import { createTheme, keyframes } from "@mui/material/styles";

/** Google's Material 3 dark colours. */
export const tone = {
  background: "#131314",
  surface: "#1E1F20",
  surfaceHigh: "#282A2C",
  surfaceHighest: "#333537",
  outline: "#8E918F",
  outlineVariant: "#444746",
  primary: "#A8C7FA",
  onPrimary: "#062E6F",
  primaryContainer: "#004A77",
  onPrimaryContainer: "#C2E7FF",
  text: "#E3E3E3",
  textVariant: "#C4C7C5",
  green: "#6DD58C",
  purple: "#D7AEFB",
  red: "#F2B8B5",
};

/** Material's motion: things enter decelerating, and leave accelerating. */
const enter = "cubic-bezier(0.05, 0.7, 0.1, 1)";
const standard = "cubic-bezier(0.2, 0, 0, 1)";

/** Cards and rows rise into place as they appear. */
export const rise = keyframes`
  from { opacity: 0; transform: translateY(8px); }
`;
export const riseIn = (delay = 0) => `${rise} 360ms ${enter} ${delay}ms both`;

export const theme = createTheme({
  cssVariables: true,
  palette: {
    mode: "dark",
    primary: { main: tone.primary, contrastText: tone.onPrimary },
    secondary: { main: tone.primaryContainer, contrastText: tone.onPrimaryContainer },
    background: { default: tone.background, paper: tone.surface },
    text: { primary: tone.text, secondary: tone.textVariant },
    divider: tone.outlineVariant,
    success: { main: tone.green },
    error: { main: tone.red },
    info: { main: tone.primary },
  },
  shape: { borderRadius: 12 },
  typography: {
    fontFamily: '"Google Sans Flex Variable", Roboto, system-ui, sans-serif',
    h1: { fontSize: 28, fontWeight: 400, lineHeight: "36px" },
    h2: { fontSize: 20, fontWeight: 500, lineHeight: "28px" },
    subtitle1: { fontWeight: 500 },
    button: { textTransform: "none", fontWeight: 500, letterSpacing: 0.1, fontSize: 14 },
  },
  transitions: { easing: { easeInOut: standard, easeOut: enter } },
  components: {
    MuiCssBaseline: {
      styleOverrides: {
        body: { WebkitFontSmoothing: "antialiased" },
        "@media (prefers-reduced-motion: reduce)": {
          "*, *::before, *::after": {
            animationDuration: "0.01ms !important",
            transitionDuration: "0.01ms !important",
          },
        },
      },
    },
    MuiPaper: { styleOverrides: { root: { backgroundImage: "none" } } },
    MuiCard: {
      defaultProps: { elevation: 0 },
      styleOverrides: { root: { borderRadius: 24, background: tone.surface } },
    },
    MuiButton: {
      defaultProps: { disableElevation: true },
      styleOverrides: {
        root: {
          borderRadius: 999,
          minHeight: 40,
          paddingInline: 20,
          whiteSpace: "nowrap",
          flexShrink: 0,
        },
        outlined: { borderColor: tone.outline },
      },
    },
    MuiIconButton: { styleOverrides: { root: { color: tone.textVariant } } },
    MuiTextField: { defaultProps: { fullWidth: true } },
    MuiOutlinedInput: {
      styleOverrides: {
        root: { borderRadius: 12, "& fieldset": { borderColor: tone.outline } },
      },
    },
    MuiChip: {
      styleOverrides: {
        root: { borderRadius: 8, fontWeight: 500 },
        outlined: { borderColor: tone.outlineVariant },
      },
    },
    MuiTabs: {
      styleOverrides: {
        indicator: { height: 3, borderRadius: "3px 3px 0 0" },
      },
    },
    MuiTab: { styleOverrides: { root: { minHeight: 56, paddingInline: 16 } } },
    MuiDialog: {
      styleOverrides: { paper: { borderRadius: 28, background: tone.surfaceHigh } },
    },
    MuiDialogActions: { styleOverrides: { root: { flexWrap: "wrap", rowGap: 8 } } },
    MuiLinearProgress: {
      styleOverrides: {
        root: { height: 4, borderRadius: 4, background: tone.surfaceHighest },
        bar: { borderRadius: 4, transition: `transform 400ms ${standard}` },
      },
    },
    MuiToggleButton: {
      styleOverrides: {
        root: {
          gap: 8,
          paddingInline: 16,
          textTransform: "none",
          whiteSpace: "nowrap",
          borderColor: tone.outline,
          "&.Mui-selected": { background: tone.primaryContainer, color: tone.onPrimaryContainer },
          "&:first-of-type": { borderRadius: "999px 0 0 999px" },
          "&:last-of-type": { borderRadius: "0 999px 999px 0" },
        },
      },
    },
    MuiCheckbox: { styleOverrides: { root: { color: tone.outline } } },
    MuiTooltip: {
      styleOverrides: {
        tooltip: { background: tone.surfaceHighest, color: tone.text, fontSize: 12 },
      },
    },
    MuiSnackbarContent: { styleOverrides: { root: { borderRadius: 8 } } },
  },
});
