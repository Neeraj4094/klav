$(document).ready(function () {

    // ─── Image Preview ───────────────────────────────────────────────
    $("#image").on("change", function () {
        const file = this.files[0];
        if (file) {
            const reader = new FileReader();
            reader.onload = function (e) {
                // Update both the form preview and the side card image
                $("#imagePreview").attr("src", e.target.result);
                $("#sideProfileImage").attr("src", e.target.result);
            };
            reader.readAsDataURL(file);
        }
    });

    // ─── Password Validation ─────────────────────────────────────────
    var validator = $("#update-password-form").validate({
        rules: {
            current_password: {
                required: true
            },
            password: {
                required: true,
                minlength: 8
            },
            confirm_password: {
                required: true,
                minlength: 8,
                equalTo: "#password"
            }
        },
        messages: {
            current_password: "Please enter your current password.",
            password: {
                required: "Please enter a new password.",
                minlength: "Password must be at least 8 characters."
            },
            confirm_password: {
                required: "Please confirm your new password.",
                minlength: "Password must be at least 8 characters.",
                equalTo: "Confirm password must match the new password."
            }
        }
    });

    // Re-validate confirm_password when new password field changes
    $("#password").on("keyup", function () {
        if ($("#confirm_password").val() !== "") {
            validator.element("#confirm_password");
        }
    });

});