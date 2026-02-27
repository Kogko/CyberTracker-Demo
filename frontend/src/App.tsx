import { BrowserRouter, Routes, Route } from "react-router-dom";
import { ThemeProvider, CssBaseline } from "@mui/material";
import theme from "./theme/theme";
import Layout from "./components/Layout";
import Dashboard from "./pages/Dashboard";
import Login from "./pages/Login";
import ArticleList from "./pages/ArticleList";
import ArticleDetail from "./pages/ArticleDetail";
import ReviewQueue from "./pages/ReviewQueue";
import GroupManagement from "./pages/GroupManagement";
import SystemManagement from "./pages/SystemManagement";
import IrrelevantArticles from "./pages/IrrelevantArticles";
import DoneArticles from "./pages/DoneArticles";
import ExportReport from "./pages/ExportReport";
import NotFound from "./pages/NotFound";

export default function App() {
  return (
    <ThemeProvider theme={theme}>
      <CssBaseline />
      <BrowserRouter>
        <Routes>
          <Route path="/login" element={<Login />} />
          <Route element={<Layout />}>
            <Route path="/" element={<Dashboard />} />
            <Route path="/articles" element={<ArticleList />} />
            <Route path="/articles/:id" element={<ArticleDetail />} />
            <Route path="/queue" element={<ReviewQueue />} />
            <Route path="/groups" element={<GroupManagement />} />
            <Route path="/systems" element={<SystemManagement />} />
            <Route path="/irrelevant" element={<IrrelevantArticles />} />
            <Route path="/done" element={<DoneArticles />} />
            <Route path="/export" element={<ExportReport />} />
            <Route path="*" element={<NotFound />} />
          </Route>
        </Routes>
      </BrowserRouter>
    </ThemeProvider>
  );
}
