package vn.edu.fleet.controller;

import jakarta.servlet.http.HttpServletRequest;
import org.springframework.security.authentication.AnonymousAuthenticationToken;
import org.springframework.security.core.Authentication;
import org.springframework.ui.Model;
import org.springframework.web.bind.annotation.ControllerAdvice;
import org.springframework.web.bind.annotation.ModelAttribute;
import vn.edu.fleet.service.NavService;

/** Đưa menu, tên người dùng và đường dẫn hiện tại vào mọi trang để khung giao diện dùng chung. */
@ControllerAdvice
public class NavAdvice {

    private final NavService nav;

    public NavAdvice(NavService nav) {
        this.nav = nav;
    }

    @ModelAttribute
    public void addShellData(Model model, Authentication auth, HttpServletRequest request) {
        if (auth == null || auth instanceof AnonymousAuthenticationToken) {
            return;
        }
        String role = RoleUtil.roleOf(auth);
        model.addAttribute("menu", nav.menuFor(role));
        model.addAttribute("roleLabel", nav.roleLabel(role));
        model.addAttribute("userName", auth.getName());
        model.addAttribute("currentPath", request.getRequestURI());
    }
}
