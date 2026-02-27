import { createTheme } from "@mui/material/styles";

/**
 * Elegent v1.0.1 Warm Light Theme — ported to MUI
 */
const theme = createTheme({
    palette: {
        mode: "light",
        primary: { main: "#FF8E29", contrastText: "#fff" },
        secondary: { main: "#27D095", contrastText: "#fff" },
        error: { main: "#F54F5F" },
        warning: { main: "#f59e0b" },
        info: { main: "#67CADF" },
        success: { main: "#27D095" },
        background: {
            default: "#FFF4EA",
            paper: "#FFFFFF",
        },
        text: {
            primary: "#050F24",
            secondary: "#6F757E",
            disabled: "#9B9FA7",
        },
        divider: "#E1E1E1",
    },
    typography: {
        fontFamily: "'IBM Plex Sans', 'Poppins', -apple-system, system-ui, sans-serif",
        h4: { fontWeight: 700 },
        h5: { fontWeight: 700 },
        h6: { fontWeight: 600 },
        subtitle1: { fontWeight: 600 },
        subtitle2: { fontWeight: 600 },
        button: { textTransform: "none", fontWeight: 600 },
    },
    shape: { borderRadius: 12 },
    shadows: [
        "none",
        "0 0 5px 1px rgba(0,0,0,0.08)",
        "0 1px 3px rgba(0,0,0,0.06)",
        "0 2px 6px rgba(0,0,0,0.08)",
        "0 4px 10px 2px rgba(0,0,0,0.1)",
        ...Array(20).fill("0 4px 10px 2px rgba(0,0,0,0.1)"),
    ] as any,
    components: {
        MuiCard: {
            styleOverrides: {
                root: {
                    borderRadius: 16,
                    boxShadow: "0 0 5px 1px rgba(0,0,0,0.08)",
                    border: "1px solid #E1E1E1",
                },
            },
        },
        MuiButton: {
            styleOverrides: {
                root: { borderRadius: 10, padding: "8px 20px" },
                containedPrimary: {
                    "&:hover": { backgroundColor: "#CC7221" },
                },
            },
        },
        MuiChip: {
            styleOverrides: {
                root: { borderRadius: 20, fontWeight: 600, fontSize: "0.75rem" },
            },
        },
        MuiTextField: {
            defaultProps: { size: "small" as const },
        },
        MuiOutlinedInput: {
            styleOverrides: {
                root: { borderRadius: 10 },
            },
        },
    },
});

export default theme;
