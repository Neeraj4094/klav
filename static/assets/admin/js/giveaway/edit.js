$(document).ready(function () {

  
    $('#edit-giveaway-form').validate({
        rules: {
            artist: {
                required: true
            },
            title: {
                required: true,
                minlength: 2
            },
            description: {
                required: true,
                minlength: 5
            },
            url: {
                required: true,
                url: true
            },
            expiry_date: {
                required: true
            }
        },

        messages: {
            artist: {
                required: "Please select an artist."
            },
            title: {
                required: "Title is required.",
                minlength: "At least 2 characters required."
            },
            description: {
                required: "Description is required.",
                minlength: "At least 5 characters required."
            },
            url: {
                required: "URL is required.",
                url: "Enter a valid URL (e.g. https://example.com)."
            },
            expiry_date: {
                required: "Expiry date is required."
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