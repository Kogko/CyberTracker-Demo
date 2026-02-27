import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import {
    Box, Card, CardContent, Typography, Chip, Stack, Button,
    Skeleton,
} from "@mui/material";
import { getReviewQueue } from "../api/client";

interface Article {
    id: number;
    title: string;
    summary: string;
    severity: string;
    risk_level: string;
    source_name: string;
    published_at: string;
    review_status: string | null;
}

const riskColors: Record<string, "error" | "warning" | "info" | "success" | "default"> = {
    Critical: "error", High: "warning", Medium: "info", Low: "success",
};

export default function ReviewQueue() {
    const navigate = useNavigate();
    const [articles, setArticles] = useState<Article[]>([]);
    const [loading, setLoading] = useState(true);
    const [totalCount, setTotalCount] = useState(0);

    const fetchQueue = () => {
        setLoading(true);
        getReviewQueue()
            .then((r) => {
                setArticles(r.data.results || r.data || []);
                setTotalCount(r.data.count || 0);
            })
            .catch(console.error)
            .finally(() => setLoading(false));
    };

    useEffect(() => { fetchQueue(); }, []);

    const statusLabel = (s: string | null) => {
        if (!s || s === "pending") return { label: "รอดำเนินการ", color: "default" as const };
        if (s === "in_progress") return { label: "กำลังดำเนินการ", color: "warning" as const };
        return { label: s, color: "default" as const };
    };

    return (
        <Box>
            <Box sx={{ display: "flex", flexDirection: { xs: "column", sm: "row" }, justifyContent: "space-between", alignItems: { xs: "stretch", sm: "center" }, gap: 1, mb: 2 }}>
                <Box>
                    <Typography variant="h5" sx={{ fontSize: { xs: "1.2rem", sm: "1.5rem" } }}>รอดำเนินการ</Typography>
                    <Typography variant="body2" color="text.secondary">
                        รายการข่าวที่ยังไม่ได้ตรวจสอบหรืออยู่ระหว่างดำเนินการ ({totalCount} รายการ)
                    </Typography>
                </Box>
                <Button variant="outlined" onClick={fetchQueue} sx={{ alignSelf: { xs: "stretch", sm: "center" } }}>รีเฟรช</Button>
            </Box>

            {loading ? (
                <Stack spacing={1.5}>
                    {[1, 2, 3, 4, 5].map((i) => <Skeleton key={i} variant="rounded" height={90} />)}
                </Stack>
            ) : articles.length === 0 ? (
                <Card>
                    <CardContent sx={{ textAlign: "center", py: 6 }}>
                        <Typography variant="h6" color="text.disabled">🎉 ไม่มีรายการรอตรวจสอบ</Typography>
                        <Typography variant="body2" color="text.secondary" sx={{ mt: 1 }}>
                            ข่าวทั้งหมดได้รับการตรวจสอบแล้ว
                        </Typography>
                    </CardContent>
                </Card>
            ) : (
                <Stack spacing={1.5}>
                    {articles.map((a) => {
                        const st = statusLabel(a.review_status);
                        return (
                            <Card
                                key={a.id}
                                sx={{ cursor: "pointer", "&:hover": { borderColor: "primary.main" }, transition: "border-color 0.2s" }}
                                onClick={() => navigate(`/articles/${a.id}`)}
                            >
                                <CardContent sx={{ py: 1.5 }}>
                                    <Box sx={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", gap: 1 }}>
                                        <Box sx={{ flex: 1, minWidth: 0 }}>
                                            <Typography variant="subtitle2" gutterBottom>{a.title}</Typography>
                                            <Stack direction="row" spacing={1} alignItems="center">
                                                <Typography variant="caption" color="text.secondary">
                                                    {a.published_at?.slice(0, 16) || "ไม่ทราบวันที่"} • {a.source_name}
                                                </Typography>
                                            </Stack>
                                            {a.summary && (
                                                <Typography variant="body2" color="text.secondary" sx={{ mt: 0.5 }} noWrap>
                                                    {a.summary.slice(0, 180)}...
                                                </Typography>
                                            )}
                                        </Box>
                                        <Stack spacing={0.5} alignItems="flex-end" sx={{ flexShrink: 0 }}>
                                            <Chip label={st.label} size="small" color={st.color} variant="outlined" />
                                            {a.risk_level && (
                                                <Chip label={a.risk_level} size="small" color={riskColors[a.risk_level] || "default"} />
                                            )}
                                        </Stack>
                                    </Box>
                                </CardContent>
                            </Card>
                        );
                    })}
                </Stack>
            )}
        </Box>
    );
}
