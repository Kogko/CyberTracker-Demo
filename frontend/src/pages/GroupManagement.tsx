import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import {
    Box, Card, CardContent, Typography, Button, TextField,
    IconButton, Stack, Dialog, DialogTitle, DialogContent,
    DialogActions, Chip, Skeleton, Checkbox, FormControlLabel,
    InputAdornment,
} from "@mui/material";
import EditIcon from "@mui/icons-material/Edit";
import DeleteIcon from "@mui/icons-material/Delete";
import AddIcon from "@mui/icons-material/Add";
import SearchIcon from "@mui/icons-material/Search";
import { getGroups, createGroup, updateGroup, deleteGroup, getSystems } from "../api/client";

interface SystemItem {
    id: number;
    name: string;
}

interface Group {
    id: number;
    name: string;
    color: string;
    description: string;
    article_count: number;
    systems: SystemItem[];
}

export default function GroupManagement() {
    const navigate = useNavigate();
    const [groups, setGroups] = useState<Group[]>([]);
    const [allSystems, setAllSystems] = useState<SystemItem[]>([]);
    const [loading, setLoading] = useState(true);
    const [dialogOpen, setDialogOpen] = useState(false);
    const [editGroup, setEditGroup] = useState<Group | null>(null);
    const [form, setForm] = useState({ name: "", color: "#3b82f6", description: "" });
    const [selectedSystemIds, setSelectedSystemIds] = useState<number[]>([]);
    const [systemSearch, setSystemSearch] = useState("");

    const fetchGroups = () => {
        setLoading(true);
        Promise.all([getGroups(), getSystems()])
            .then(([groupsRes, systemsRes]) => {
                setGroups(groupsRes.data.results || groupsRes.data || []);
                setAllSystems(systemsRes.data.results || systemsRes.data || []);
            })
            .catch(console.error)
            .finally(() => setLoading(false));
    };

    useEffect(() => { fetchGroups(); }, []);

    const openCreate = () => {
        setEditGroup(null);
        setForm({ name: "", color: "#3b82f6", description: "" });
        setSelectedSystemIds([]);
        setSystemSearch("");
        setDialogOpen(true);
    };

    const openEdit = (g: Group) => {
        setEditGroup(g);
        setForm({ name: g.name, color: g.color, description: g.description });
        setSelectedSystemIds(g.systems?.map((s) => s.id) || []);
        setSystemSearch("");
        setDialogOpen(true);
    };

    const toggleSystem = (sysId: number) => {
        setSelectedSystemIds((prev) =>
            prev.includes(sysId) ? prev.filter((id) => id !== sysId) : [...prev, sysId]
        );
    };

    const handleSave = async () => {
        try {
            const payload = { ...form, system_ids: selectedSystemIds };
            if (editGroup) {
                await updateGroup(editGroup.id, payload);
            } else {
                await createGroup(payload);
            }
            setDialogOpen(false);
            fetchGroups();
        } catch (e) {
            console.error(e);
        }
    };

    const handleDelete = async (id: number) => {
        if (!confirm("ยืนยันลบกลุ่มนี้?")) return;
        await deleteGroup(id);
        fetchGroups();
    };


    return (
        <Box>
            <Box sx={{ display: "flex", flexDirection: { xs: "column", sm: "row" }, justifyContent: "space-between", alignItems: { xs: "stretch", sm: "center" }, gap: 1, mb: 2 }}>
                <Box>
                    <Typography variant="h5" sx={{ fontSize: { xs: "1.2rem", sm: "1.5rem" } }}>จัดการกลุ่มข่าว</Typography>
                    <Typography variant="body2" color="text.secondary">สร้างและจัดการกลุ่มสำหรับจัดระเบียบข่าว</Typography>
                </Box>
                <Button variant="contained" startIcon={<AddIcon />} onClick={openCreate} sx={{ alignSelf: { xs: "stretch", sm: "center" } }}>เพิ่มกลุ่ม</Button>
            </Box>

            {loading ? (
                <Stack spacing={1.5}>
                    {[1, 2, 3].map((i) => <Skeleton key={i} variant="rounded" height={80} />)}
                </Stack>
            ) : groups.length === 0 ? (
                <Card>
                    <CardContent sx={{ textAlign: "center", py: 6 }}>
                        <Typography variant="h6" color="text.disabled">📂 ยังไม่มีกลุ่ม</Typography>
                        <Typography variant="body2" color="text.secondary" sx={{ mt: 1 }}>
                            กดปุ่ม "เพิ่มกลุ่ม" เพื่อสร้างกลุ่มแรก
                        </Typography>
                    </CardContent>
                </Card>
            ) : (
                <Stack spacing={1.5}>
                    {groups.map((g) => (
                        <Card key={g.id} sx={{ cursor: "pointer", "&:hover": { borderColor: "primary.main", boxShadow: 2 }, transition: "all 0.15s" }} onClick={() => navigate(`/articles?group=${g.id}`)}>
                            <CardContent sx={{ py: 1.5, px: { xs: 1.5, sm: 2 } }}>
                                <Box sx={{ display: "flex", alignItems: "center", gap: { xs: 1, sm: 1.5 }, flexWrap: "wrap" }}>
                                    <Box sx={{ width: 12, height: 12, borderRadius: "50%", bgcolor: g.color, flexShrink: 0 }} />
                                    <Box sx={{ flex: 1, minWidth: 0 }}>
                                        <Typography variant="subtitle2">{g.name}</Typography>
                                        {g.description && (
                                            <Typography variant="caption" color="text.secondary">{g.description}</Typography>
                                        )}
                                        {g.systems && g.systems.length > 0 && (
                                            <Stack direction="row" spacing={0.5} flexWrap="wrap" sx={{ mt: 0.5, gap: 0.5 }}>
                                                {g.systems.map((s) => (
                                                    <Chip key={s.id} label={s.name} size="small" variant="outlined" color="info" sx={{ fontSize: "0.7rem" }} />
                                                ))}
                                            </Stack>
                                        )}
                                    </Box>
                                    <Chip label={`${g.article_count} ข่าว`} size="small" variant="outlined"
                                        color={g.article_count > 0 ? "primary" : "default"}
                                        sx={{ cursor: "pointer" }}
                                    />
                                    <IconButton size="small" onClick={(e) => { e.stopPropagation(); openEdit(g); }}><EditIcon fontSize="small" /></IconButton>
                                    <IconButton size="small" color="error" onClick={(e) => { e.stopPropagation(); handleDelete(g.id); }}>
                                        <DeleteIcon fontSize="small" />
                                    </IconButton>
                                </Box>
                            </CardContent>
                        </Card>
                    ))}
                </Stack>
            )}

            {/* Create / Edit Dialog */}
            <Dialog open={dialogOpen} onClose={() => setDialogOpen(false)} maxWidth="xs" fullWidth>
                <DialogTitle>{editGroup ? "แก้ไขกลุ่ม" : "สร้างกลุ่มใหม่"}</DialogTitle>
                <DialogContent>
                    <TextField
                        fullWidth label="ชื่อกลุ่ม" value={form.name}
                        onChange={(e) => setForm({ ...form, name: e.target.value })}
                        sx={{ mt: 1, mb: 2 }}
                    />

                    {/* Free color picker */}
                    <Typography variant="caption" fontWeight={600} color="text.secondary">เลือกสี:</Typography>
                    <Box sx={{ display: "flex", alignItems: "center", gap: 1.5, mt: 0.5, mb: 2 }}>
                        <input
                            type="color"
                            value={form.color}
                            onChange={(e) => setForm({ ...form, color: e.target.value })}
                            style={{
                                width: 44, height: 44, border: "2px solid #E1E1E1",
                                borderRadius: 8, cursor: "pointer", padding: 2,
                                background: "transparent",
                            }}
                        />
                        <TextField
                            value={form.color}
                            onChange={(e) => setForm({ ...form, color: e.target.value })}
                            size="small"
                            sx={{ width: 120 }}
                            placeholder="#3b82f6"
                        />
                        <Box sx={{ width: 32, height: 32, borderRadius: "50%", bgcolor: form.color, border: "1px solid #ccc" }} />
                    </Box>

                    {/* System selection */}
                    {allSystems.length > 0 && (
                        <Box sx={{ mb: 2 }}>
                            <Typography variant="caption" fontWeight={600} color="text.secondary">
                                ระบบที่เกี่ยวข้อง:
                            </Typography>
                            <Box sx={{
                                border: "1px solid #E1E1E1", borderRadius: 1, mt: 0.5,
                            }}>
                                <TextField
                                    placeholder="ค้นหาระบบ..."
                                    size="small"
                                    fullWidth
                                    value={systemSearch}
                                    onChange={(e) => setSystemSearch(e.target.value)}
                                    sx={{ px: 1, pt: 1, "& .MuiOutlinedInput-root": { height: 32, fontSize: "0.8rem" } }}
                                    InputProps={{
                                        startAdornment: (
                                            <InputAdornment position="start">
                                                <SearchIcon sx={{ fontSize: 16, color: "text.disabled" }} />
                                            </InputAdornment>
                                        ),
                                    }}
                                />
                                <Box sx={{ maxHeight: 160, overflow: "auto", p: 1 }}>
                                    {allSystems
                                        .filter((sys) => !systemSearch || sys.name.toLowerCase().includes(systemSearch.toLowerCase()))
                                        .map((sys) => (
                                            <FormControlLabel
                                                key={sys.id}
                                                control={
                                                    <Checkbox
                                                        checked={selectedSystemIds.includes(sys.id)}
                                                        onChange={() => toggleSystem(sys.id)}
                                                        size="small"
                                                    />
                                                }
                                                label={sys.name}
                                            />
                                        ))}
                                </Box>
                            </Box>
                        </Box>
                    )}

                    <TextField
                        fullWidth label="คำอธิบาย (ไม่จำเป็น)" value={form.description}
                        onChange={(e) => setForm({ ...form, description: e.target.value })}
                        multiline rows={2}
                    />
                </DialogContent>
                <DialogActions>
                    <Button onClick={() => setDialogOpen(false)}>ยกเลิก</Button>
                    <Button variant="contained" onClick={handleSave} disabled={!form.name}>บันทึก</Button>
                </DialogActions>
            </Dialog>
        </Box>
    );
}
