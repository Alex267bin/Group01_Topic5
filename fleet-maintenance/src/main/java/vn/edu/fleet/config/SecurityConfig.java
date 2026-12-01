package vn.edu.fleet.config;

import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.security.config.annotation.web.builders.HttpSecurity;
import org.springframework.security.core.userdetails.User;
import org.springframework.security.core.userdetails.UserDetailsService;
import org.springframework.security.crypto.bcrypt.BCryptPasswordEncoder;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.security.provisioning.InMemoryUserDetailsManager;
import org.springframework.security.web.SecurityFilterChain;

@Configuration
public class SecurityConfig {

    @Bean
    public PasswordEncoder passwordEncoder() {
        return new BCryptPasswordEncoder();
    }

    /** Tài khoản demo trong bộ nhớ. Khi có CSDL sẽ thay bằng bảng users. */
    @Bean
    public UserDetailsService users(PasswordEncoder enc) {
        String pw = enc.encode("123456");
        return new InMemoryUserDetailsManager(
            User.withUsername("admin").password(pw).roles("ADMIN").build(),
            User.withUsername("dieuphoi").password(pw).roles("COORDINATOR").build(),
            User.withUsername("taixe").password(pw).roles("DRIVER").build(),
            User.withUsername("kythuat").password(pw).roles("TECHNICIAN").build());
    }

    @Bean
    public SecurityFilterChain filterChain(HttpSecurity http) throws Exception {
        http.authorizeHttpRequests(auth -> auth
                .requestMatchers("/login", "/css/**").permitAll()
                .requestMatchers("/admin/**").hasRole("ADMIN")
                .requestMatchers("/fleet/**").hasRole("COORDINATOR")
                .requestMatchers("/driver/**").hasRole("DRIVER")
                .requestMatchers("/technician/**").hasRole("TECHNICIAN")
                .anyRequest().authenticated())
            .formLogin(f -> f.loginPage("/login").defaultSuccessUrl("/", true))
            .logout(l -> l.logoutSuccessUrl("/login?logout"));
        return http.build();
    }
}
