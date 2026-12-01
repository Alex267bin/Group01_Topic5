package vn.edu.fleet.controller;

import org.springframework.http.HttpStatus;
import org.springframework.security.core.Authentication;
import org.springframework.stereotype.Controller;
import org.springframework.ui.Model;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.server.ResponseStatusException;
import jakarta.servlet.http.HttpServletRequest;
import vn.edu.fleet.service.NavService;

@Controller
public class HomeController {

    private final NavService nav;

    public HomeController(NavService nav) {
        this.nav = nav;
    }

    @GetMapping("/login")
    public String login() {
        return "login";
    }

    /** Sau khi đăng nhập, chuyển người dùng tới trang đầu tiên của vai trò. */
    @GetMapping("/")
    public String home(Authentication auth) {
        return "redirect:" + nav.homeFor(RoleUtil.roleOf(auth));
    }

    /** Mọi màn hình trong menu tạm dùng chung trang khung; mỗi màn hình sẽ được thay dần bằng trang thật. */
    @GetMapping("/{area:admin|fleet|driver|technician}/{page}")
    public String screen(HttpServletRequest request, Model model) {
        String title = nav.titleOf(request.getRequestURI())
            .orElseThrow(() -> new ResponseStatusException(HttpStatus.NOT_FOUND));
        model.addAttribute("pageTitle", title);
        return "placeholder";
    }
}
