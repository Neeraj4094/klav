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

    $('#create-artist-merch-form').validate({
        ignore: [],
        rules: {
            artist: {
                required: true
            },
            title: {
                required: true,
                minlength: 2
            },
            url: {
                required: true,
                url: true
            },
            image: {
                required: true,
                accept: "image/*",
                maxFileSize: 10 * 1024 * 1024, 
                minFileSize: 10 * 1024 
            },
            price: {
                required: true,
                number: true,
                min: 0
            },
            description: {
                minlength: 5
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
            url: {
                required: "URL is required.",
                url: "Enter a valid URL (e.g. https://example.com)."
            },
            image: {
                required: "Please upload an image.",
                accept: "Only image files allowed.",
                maxFileSize: "Max size is 10MB.",
                minFileSize: "Minimum size is 10KB."
            },
            price: {
                required: "Price is required.",
                number: "Enter a valid number.",
                min: "Price must be greater than 0."
            },
            description: {
                minlength: "Description should be at least 5 characters."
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

        unhighlight: function (error, element) {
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