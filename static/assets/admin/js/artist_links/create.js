$(document).ready(function () {

    $('#create-artist-link-form').validate({
        rules: {
            artist: {
                required: true
            },
            platform: {
                required: true,
                minlength: 2
            },
            url: {
                required: true,
                url: true
            },
            label: {
                minlength: 2
            }
        },

        messages: {
            artist: {
                required: "Please select an artist."
            },
            platform: {
                required: "Platform is required.",
                minlength: "At least 2 characters required."
            },
            url: {
                required: "URL is required.",
                url: "Enter a valid URL (e.g. https://example.com)."
            },
            label: {
                minlength: "At least 2 characters required."
            }
        },

        errorElement: 'div',
        errorClass: 'text-danger small mt-1',

        errorPlacement: function (error, element) {
            error.insertAfter(element);
        },

        highlight: function (element) {
            $(element).addClass('is-invalid');
        },

        unhighlight: function (element) {
            $(element).removeClass('is-invalid');
        },

        submitHandler: function (form) {
            const $btn = $(form).find('button[type="submit"]');
            $btn.prop('disabled', true)
                .html('<i class="mdi mdi-loading mdi-spin"></i> Saving...');
            form.submit();
        }
    });

});