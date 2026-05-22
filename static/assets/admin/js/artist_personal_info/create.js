$(document).ready(function () {

    $('#create-artist-personal-info-form').validate({
        rules: {
            artist: {
                required: true
            },
            details: {
                required: true,
                minlength: 10
            }
        },

        messages: {
            artist: {
                required: "Please select an artist."
            },
            details: {
                required: "Details are required.",
                minlength: "At least 10 characters required."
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