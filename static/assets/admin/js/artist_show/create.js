$(document).ready(function () {

    $.validator.addMethod("maxFileSize", function (value, element, param) {
        if (element.files && element.files[0]) {
            return element.files[0].size <= param;
        }
        return true;
    }, "File size must not exceed limit.");

    $.validator.addMethod("minFileSize", function (value, element, param) {
        if (element.files && element.files[0]) {
            return element.files[0].size >= param;
        }
        return true;
    }, "File size is too small.");

    $('#create-artist-show-form').validate({
        rules: {
            artist: {
                required: true
            },
            venue: {
                required: true,
                minlength: 2
            },
            city: {
                required: true,
                minlength: 2
            },
            country: {
                required: true,
                minlength: 2
            },
            event_date: {
                required: true,
                date: true
            },
            description: {
                minlength: 5
            },
            ticket_url: {
                required: true,
                url: true
            },
            current_status: {
                required: true
            },
            image: {
                required: true,
                accept: "image/*",
                maxFileSize: 10 * 1024 * 1024,
                minFileSize: 10 * 1024
            }
        },

        messages: {
            artist: {
                required: "Please select an artist."
            },
            venue: {
                required: "Venue is required.",
                minlength: "At least 2 characters required."
            },
            city: {
                required: "City is required.",
                minlength: "At least 2 characters required."
            },
            country: {
                required: "Country is required.",
                minlength: "At least 2 characters required."
            },
            event_date: {
                required: "Event date is required.",
                date: "Enter a valid date."
            },
            description: {
                minlength: "Description should be at least 5 characters."
            },
            ticket_url: {
                required: "Ticket URL is required.",
                url: "Enter a valid URL (e.g. https://tickets.example.com)."
            },
            current_status: {
                required: "Please select a status."
            },
            image: {
                required: "Please upload an event image.",
                accept: "Only image files allowed.",
                maxFileSize: "Max size is 10MB.",
                minFileSize: "Minimum size is 10KB."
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