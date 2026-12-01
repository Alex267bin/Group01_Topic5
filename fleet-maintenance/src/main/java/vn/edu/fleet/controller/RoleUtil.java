package vn.edu.fleet.controller;

import org.springframework.security.core.Authentication;
import org.springframework.security.core.GrantedAuthority;

final class RoleUtil {
    private RoleUtil() {}

    /** Lấy tên vai trò (ADMIN, COORDINATOR, ...) từ tài khoản đang đăng nhập. */
    static String roleOf(Authentication auth) {
        return auth.getAuthorities().stream()
            .map(GrantedAuthority::getAuthority)
            .filter(a -> a.startsWith("ROLE_"))
            .map(a -> a.substring(5))
            .findFirst()
            .orElse("");
    }
}
