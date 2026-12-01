package vn.edu.fleet.service;

import java.util.List;
import java.util.Map;
import java.util.Optional;
import org.springframework.stereotype.Service;

/** Menu điều hướng theo vai trò. Thêm màn hình mới chỉ cần thêm một dòng ở đây. */
@Service
public class NavService {

    public record NavItem(String label, String path) {}

    private static final Map<String, List<NavItem>> MENUS = Map.of(
        "ADMIN", List.of(
            new NavItem("Tài khoản và phân quyền", "/admin/users"),
            new NavItem("Báo cáo và thống kê", "/admin/reports")),
        "COORDINATOR", List.of(
            new NavItem("Bảng điều khiển", "/fleet/dashboard"),
            new NavItem("Phương tiện", "/fleet/vehicles"),
            new NavItem("Định mức bảo trì", "/fleet/rules"),
            new NavItem("Phiếu bảo trì", "/fleet/tickets"),
            new NavItem("Sự cố", "/fleet/incidents"),
            new NavItem("Vật tư phụ tùng", "/fleet/parts"),
            new NavItem("Báo cáo và thống kê", "/fleet/reports")),
        "DRIVER", List.of(
            new NavItem("Xe của tôi", "/driver/vehicle"),
            new NavItem("Cập nhật ODO", "/driver/odo"),
            new NavItem("Báo cáo sự cố", "/driver/incidents")),
        "TECHNICIAN", List.of(
            new NavItem("Phiếu được giao", "/technician/tickets")));

    private static final Map<String, String> ROLE_LABELS = Map.of(
        "ADMIN", "Quản trị viên",
        "COORDINATOR", "Điều phối viên đội xe",
        "DRIVER", "Tài xế",
        "TECHNICIAN", "Kỹ thuật viên");

    public List<NavItem> menuFor(String role) {
        return MENUS.getOrDefault(role, List.of());
    }

    /** Trang đầu tiên của vai trò, dùng sau khi đăng nhập. */
    public String homeFor(String role) {
        List<NavItem> menu = menuFor(role);
        return menu.isEmpty() ? "/login" : menu.get(0).path();
    }

    public String roleLabel(String role) {
        return ROLE_LABELS.getOrDefault(role, role);
    }

    public Optional<String> titleOf(String path) {
        return MENUS.values().stream()
            .flatMap(List::stream)
            .filter(i -> i.path().equals(path))
            .map(NavItem::label)
            .findFirst();
    }
}
