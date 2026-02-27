import { useEffect, useState } from "react";
import { useNavigate, useSearchParams } from "react-router-dom";
import {
    Box, Card, CardContent, Typography, TextField, Chip, Stack,
    InputAdornment, Button, Skeleton, Pagination,
} from "@mui/material";
import SearchIcon from "@mui/icons-material/Search";
import DevicesIcon from "@mui/icons-material/Devices";
import CalendarTodayIcon from "@mui/icons-material/CalendarToday";
import FolderIcon from "@mui/icons-material/Folder";
import { getArticles, getGroups } from "../api/client";

interface Article {
    id: number;
    title: string;
    summary: string;
    severity: string;
    risk_level: string;
    source_name: string;
    published_at: string;
    review_status: string | null;
    groups: { id: number; name: string; color: string }[];
    systems: { id: number; name: string }[];
}

interface GroupItem {
    id: number;
    name: string;
    color: string;
    article_count: number;
}

const riskColors: Record<string, "error" | "warning" | "info" | "success" | "default"> = {
    Critical: "error",
    High: "warning",
    Medium: "info",
    Low: "success",
};

export default function ArticleList() {
    const navigate = useNavigate();
    const [searchParams, setSearchParams] = useSearchParams();
    const [articles, setArticles] = useState<Article[]>([]);
    const [loading, setLoading] = useState(true);
    const [search, setSearch] = useState("");
    const [risk, setRisk] = useState("");
    const [totalCount, setTotalCount] = useState(0);
    const [page, setPage] = useState(1);
    const [dateFrom, setDateFrom] = useState("");
    const [dateTo, setDateTo] = useState("");
    const [groupId, setGroupId] = useState(searchParams.get("group") || "");
    const [allGroups, setAllGroups] = useState<GroupItem[]>([]);

    // Fetch groups for the filter dropdown
    useEffect(() => {
        getGroups()
            .then((r) => setAllGroups(r.data.results || r.data || []))
            .catch(console.error);
    }, []);

    const buildParams = () => {
        const params: Record<string, string> = {};
        if (search) params.q = search;
        if (risk) params.risk = risk;
        if (dateFrom) params.date_from = dateFrom;
        if (dateTo) params.date_to = dateTo;
        if (groupId) params.group = groupId;
        return params;
    };

    const fetchArticles = (params: Record<string, string> = {}) => {
        setLoading(true);
        getArticles({ ...params, page: String(page) })
            .then((r) => {
                setArticles(r.data.results || []);
                setTotalCount(r.data.count || 0);
            })
            .catch(console.error)
            .finally(() => setLoading(false));
    };

    useEffect(() => {
        fetchArticles(buildParams());
    }, [risk, page, dateFrom, dateTo, groupId]);

    const handleSearch = (e: React.FormEvent) => {
        e.preventDefault();
        setPage(1);
        fetchArticles(buildParams());
    };

    const statusLabel = (s: string | null) => {
        if (!s) return { label: "ยังไม่ตรวจ", color: "default" as const };
        if (s === "done") return { label: "ดำเนินการแล้ว", color: "success" as const };
        if (s === "in_progress") return { label: "กำลังดำเนินการ", color: "warning" as const };
        return { label: "รอดำเนินการ", color: "default" as const };
    };

    return (
        <Box>
            <Box sx={{ display: "flex", flexDirection: { xs: "column", sm: "row" }, justifyContent: "space-between", alignItems: { xs: "stretch", sm: "center" }, gap: 1, mb: 2 }}>
                <Box>
                    <Typography variant="h5" sx={{ fontSize: { xs: "1.2rem", sm: "1.5rem" } }}>รายการข่าวภัยคุกคามไซเบอร์</Typography>
                    <Typography variant="body2" color="text.secondary">สรุปข่าวจากหลายแหล่งข่าว</Typography>
                </Box>
                <Button variant="contained" onClick={() => fetchArticles()} sx={{ alignSelf: { xs: "stretch", sm: "center" } }}>ดึงข่าวใหม่</Button>
            </Box>

            {/* Filters */}
            <Card sx={{ mb: 2 }}>
                <CardContent sx={{ py: 1.5 }}>
                    <Stack direction="row" spacing={1} flexWrap="wrap" alignItems="center" sx={{ mb: 1 }}>
                        <Typography variant="caption" fontWeight={600} color="text.disabled" sx={{ minWidth: 60 }}>
                            ความเสี่ยง:
                        </Typography>
                        {["", "critical", "high", "medium", "low"].map((r) => (
                            <Chip
                                key={r}
                                label={r || "ทั้งหมด"}
                                size="small"
                                variant={risk === r ? "filled" : "outlined"}
                                color={risk === r ? "primary" : "default"}
                                onClick={() => { setRisk(r); setPage(1); }}
                                sx={{ textTransform: "capitalize" }}
                            />
                        ))}
                    </Stack>

                    {/* Date Range Filter */}
                    <Stack direction="row" spacing={1} flexWrap="wrap" alignItems="center">
                        <CalendarTodayIcon sx={{ fontSize: 16, color: "text.disabled" }} />
                        <Typography variant="caption" fontWeight={600} color="text.disabled" sx={{ minWidth: 50 }}>
                            ช่วงวันที่:
                        </Typography>
                        <TextField
                            type="date"
                            size="small"
                            value={dateFrom}
                            onChange={(e) => { setDateFrom(e.target.value); setPage(1); }}
                            InputLabelProps={{ shrink: true }}
                            sx={{ width: 160, "& input": { py: 0.5, fontSize: "0.8rem" } }}
                        />
                        <Typography variant="caption" color="text.disabled">ถึง</Typography>
                        <TextField
                            type="date"
                            size="small"
                            value={dateTo}
                            onChange={(e) => { setDateTo(e.target.value); setPage(1); }}
                            InputLabelProps={{ shrink: true }}
                            sx={{ width: 160, "& input": { py: 0.5, fontSize: "0.8rem" } }}
                        />
                        {(dateFrom || dateTo) && (
                            <Chip
                                label="ล้าง"
                                size="small"
                                variant="outlined"
                                color="default"
                                onDelete={() => { setDateFrom(""); setDateTo(""); setPage(1); }}
                            />
                        )}
                    </Stack>

                    {/* Group Filter */}
                    {allGroups.length > 0 && (
                        <Stack direction="row" spacing={1} flexWrap="wrap" alignItems="center" sx={{ mt: 1 }}>
                            <FolderIcon sx={{ fontSize: 16, color: "text.disabled" }} />
                            <Typography variant="caption" fontWeight={600} color="text.disabled" sx={{ minWidth: 50 }}>
                                กลุ่มข่าว:
                            </Typography>
                            <Chip
                                label="ทั้งหมด"
                                size="small"
                                variant={groupId === "" ? "filled" : "outlined"}
                                color={groupId === "" ? "primary" : "default"}
                                onClick={() => { setGroupId(""); setSearchParams({}); setPage(1); }}
                            />
                            {allGroups.map((g) => (
                                <Chip
                                    key={g.id}
                                    label={g.name}
                                    size="small"
                                    variant={groupId === String(g.id) ? "filled" : "outlined"}
                                    color={groupId === String(g.id) ? "primary" : "default"}
                                    onClick={() => { setGroupId(String(g.id)); setSearchParams({ group: String(g.id) }); setPage(1); }}
                                    icon={<Box sx={{ width: 8, height: 8, borderRadius: "50%", bgcolor: g.color, ml: 0.5 }} />}
                                />
                            ))}
                        </Stack>
                    )}
                </CardContent>
            </Card>

            {/* Search */}
            <Box component="form" onSubmit={handleSearch} sx={{ display: "flex", gap: 1, mb: 2 }}>
                <TextField
                    placeholder="ค้นหาข่าว, CVE, คำสำคัญ..."
                    value={search}
                    onChange={(e) => setSearch(e.target.value)}
                    size="small"
                    sx={{ flex: 1 }}
                    InputProps={{
                        startAdornment: (
                            <InputAdornment position="start">
                                <SearchIcon sx={{ fontSize: 18, color: "text.disabled" }} />
                            </InputAdornment>
                        ),
                    }}
                />
                <Button type="submit" variant="contained" size="small">ค้นหา</Button>
            </Box>

            <Typography variant="caption" color="text.disabled" sx={{ mb: 1, display: "block" }}>
                แสดง {articles.length} จาก {totalCount} รายการ
            </Typography>

            {/* Articles */}
            {loading ? (
                <Stack spacing={1.5}>
                    {[1, 2, 3].map((i) => <Skeleton key={i} variant="rounded" height={100} />)}
                </Stack>
            ) : (
                <Stack spacing={1.5}>
                    {articles.map((a) => {
                        const st = statusLabel(a.review_status);
                        return (
                            <Card
                                key={a.id}
                                sx={{ cursor: "pointer", "&:hover": { borderColor: "primary.main" } }}
                                onClick={() => navigate(`/articles/${a.id}`)}
                            >
                                <CardContent sx={{ py: 1.5, px: { xs: 1.5, sm: 2 } }}>
                                    <Box sx={{ display: "flex", flexDirection: { xs: "column", sm: "row" }, justifyContent: "space-between", alignItems: { xs: "stretch", sm: "flex-start" }, gap: 1 }}>
                                        <Box sx={{ flex: 1, minWidth: 0 }}>
                                            <Typography variant="subtitle2" gutterBottom sx={{ fontSize: { xs: "0.82rem", sm: "0.875rem" } }}>{a.title}</Typography>
                                            <Typography variant="caption" color="text.secondary">
                                                {a.published_at?.slice(0, 16) || "ไม่ทราบวันที่"} • {a.source_name}
                                            </Typography>
                                            {a.summary && (
                                                <Typography variant="body2" color="text.secondary" sx={{ mt: 0.5, display: { xs: "none", sm: "block" } }} noWrap>
                                                    {a.summary.slice(0, 200)}...
                                                </Typography>
                                            )}
                                            {a.systems && a.systems.length > 0 && (
                                                <Stack direction="row" spacing={0.5} sx={{ mt: 0.5, flexWrap: "wrap", gap: 0.5 }}>
                                                    <DevicesIcon sx={{ fontSize: 14, color: "text.disabled", mt: 0.2 }} />
                                                    {a.systems.map((sys) => (
                                                        <Chip key={sys.id} label={sys.name} size="small" variant="outlined"
                                                            sx={{ height: 20, fontSize: "0.7rem", borderColor: "#26a69a", color: "#26a69a" }}
                                                        />
                                                    ))}
                                                </Stack>
                                            )}
                                        </Box>
                                        <Stack direction={{ xs: "row", sm: "column" }} spacing={0.5} alignItems={{ xs: "flex-start", sm: "flex-end" }} sx={{ flexShrink: 0 }}>
                                            <Chip label={st.label} size="small" color={st.color} variant="outlined" />
                                            {a.risk_level && (
                                                <Chip label={a.risk_level} size="small" color={riskColors[a.risk_level] || "default"} variant="outlined" />
                                            )}
                                        </Stack>
                                    </Box>
                                </CardContent>
                            </Card>
                        );
                    })}
                </Stack>
            )}

            {/* Pagination */}
            {totalCount > 50 && (
                <Box sx={{ display: "flex", justifyContent: "center", mt: 3 }}>
                    <Pagination
                        count={Math.ceil(totalCount / 50)}
                        page={page}
                        onChange={(_, p) => setPage(p)}
                        color="primary"
                    />
                </Box>
            )}
        </Box>
    );
}
