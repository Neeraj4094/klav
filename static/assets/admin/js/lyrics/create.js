$(document).ready(function () {

    $('#create-lyrics-form').validate({
        rules: {
            song: {
                required: true
            },
            language: {
                required: true,
                minlength: 2,
                maxlength: 10
            },
            content: {
                required: true,
                minlength: 10
            }
        },

        messages: {
            song: {
                required: "Please select a song."
            },
            language: {
                required: "Language is required.",
                minlength: "At least 2 characters required.",
                maxlength: "Language code cannot exceed 10 characters."
            },
            content: {
                required: "Lyrics content is required.",
                minlength: "Lyrics must be at least 10 characters."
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