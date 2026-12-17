// 公共 JS：请求封装、提示、字段错误、分页跳转。

function getCookie(name) {
    const value = "; " + document.cookie;
    const parts = value.split("; " + name + "=");
    if (parts.length === 2) {
        return parts.pop().split(";").shift();
    }
    return "";
}

// 统一 Ajax 请求，data 可传 FormData 或普通对象
async function api(url, data) {
    const options = {
        method: "POST",
        headers: {"X-CSRFToken": getCookie("csrftoken")},
    };
    if (data instanceof FormData) {
        options.body = data;
    } else {
        const params = new URLSearchParams();
        Object.keys(data || {}).forEach(function (key) {
            params.append(key, data[key]);
        });
        options.body = params;
        options.headers["Content-Type"] = "application/x-www-form-urlencoded";
    }
    const response = await fetch(url, options);
    return response.json();
}

// 顶部轻提示
function toast(message) {
    let box = document.getElementById("toast-box");
    if (!box) {
        box = document.createElement("div");
        box.id = "toast-box";
        box.style.cssText =
            "position:fixed;top:70px;left:50%;transform:translateX(-50%);" +
            "z-index:99;background:#333;color:#fff;padding:9px 18px;border-radius:6px;" +
            "font-size:13px;box-shadow:0 2px 8px rgba(0,0,0,.2)";
        document.body.appendChild(box);
    }
    box.textContent = message;
    box.style.display = "block";
    clearTimeout(box._timer);
    box._timer = setTimeout(function () {
        box.style.display = "none";
    }, 2200);
}

// 处理字段级错误
function showFieldErrors(errors) {
    document.querySelectorAll(".field-error").forEach(function (el) {
        el.textContent = "";
    });
    Object.keys(errors).forEach(function (field) {
        const el = document.getElementById("error-" + field);
        if (el) {
            el.textContent = errors[field].join("；");
        }
    });
}

// 分页跳转
function goPage(page) {
    const url = new URL(window.location.href);
    url.searchParams.set("page", page);
    window.location.href = url.toString();
}

// 确认弹窗
function confirmAction(message) {
    return window.confirm(message);
}
