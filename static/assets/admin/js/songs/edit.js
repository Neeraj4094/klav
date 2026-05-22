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

    $('#edit-song-form').validate({
        rules: {
            title: {
                required: true,
                minlength: 2
            },
            artist: {
                required: true
            },
            album: {
                required: true,
                minlength: 2
            },
            release_date: {
                required: true,
                date: true
            },
            streaming_links: {
                minlength: 5
            },
            image: {
                required: function () {
                    const existing = $('#existing_image').val();
                    const input = $('#id_image')[0];
                    return !(existing || (input && input.files.length > 0));
                },
                accept: "image/*",
                maxFileSize: 10 * 1024 * 1024,
                minFileSize: 10 * 1024
            },

            file: {
                required: function () {
                    const existing = $('#existing_file').val();
                    const input = $('#id_file')[0];
                    return !(existing || (input && input.files.length > 0));
                },
                extension: "mp3"
            },
            description: {
                minlength: 5
            }
        },

        messages: {
            title: {
                required: "Title is required.",
                minlength: "At least 2 characters required."
            },
            artist: {
                required: "Please select an artist."
            },
            album: {
                required: "Album is required.",
                minlength: "At least 2 characters required."
            },
            release_date: {
                required: "Release date is required.",
                date: "Enter a valid date."
            },
            streaming_links: {
                minlength: "Enter valid links."
            },
            image: {
                required: "Please upload an image.",
                accept: "Only image files allowed.",
                maxFileSize: "Max size is 10MB.",
                minFileSize: "Minimum size is 10KB."
            },
            file: {
                required: "Please upload a song file.",
                extension: "Only MP3 files are allowed."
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