$(document).ready(function () {

let artist_shows_table = $('#admin-artist-shows-list').DataTable({

    serverSide: true,
    sAjaxSource: admin_artist_shows_list,

    columns: [
        { name: "uuid", data: 0, visible: false },
        { name: "artist__name", data: 1 },
        { 
            name: "venue", 
            data: 2,
            render: function(data) {
                if (!data) return "------";
                let words = data.split(" ");
                return words.slice(0, 3).join(" ") + (words.length > 3 ? "..." : "");
            }
        },
        { 
            name: "city", 
            data: 3,
            render: function(data) {
                if (!data) return "------";
                let words = data.split(" ");
                return words.slice(0, 3).join(" ") + (words.length > 3 ? "..." : "");
            }
        },
        { 
            name: "country", 
            data: 4,
            render: function(data) {
                if (!data) return "------";
                let words = data.split(" ");
                return words.slice(0, 3).join(" ") + (words.length > 3 ? "..." : "");
            }
        },
        { name: "event_date", data: 5 },
        { 
            name: "expired_status", 
            data: 9,   // ⚠️ adjust index based on your response
            orderable: false,
            render: function(data) {
                if (!data) return "-";

                if (data === "Expired") {
                    return `<button class="badge bg-danger border-0">Expired</button>`;
                } else {
                    return `<button class="badge bg-success border-0">Upcoming</button>`;
                }
            }
        },
        { 
            name: "current_status", 
            data: 6,
            render: function(data) {
                if (!data) return "------";
                let formatted = data.replace(/_/g, " ").toLowerCase();
                return formatted.charAt(0).toUpperCase() + formatted.slice(1);
            }
        },
        {
            name: "image",
            data: 7,
            orderable: false,
            render: function(data) {
                if (data) {
                    return `<img src="/media/${data}" width="40" height="40" style="border-radius:6px;object-fit:cover">`;
                }
                return "-";
            }
        },
        {
            name: "created_at",
            data: 8,
            render: function (data, type) {

                if (type === "display") {

                    if (data) {

                        let date = new Date(data);

                        return date.toLocaleString('en-GB', {
                                timeZone: 'UTC',
                                day: '2-digit',
                                month: '2-digit',
                                year: 'numeric',
                                hour: '2-digit',
                                minute: '2-digit',
                                second: '2-digit',
                                hour12: false
                            });

                    } else {
                        return "—";
                    }
                }

                return data;
            }
        },
        {
            data: null,
            orderable: false,
            render: function(data, type, row){

                return `
                    <a href="/admin/artist-shows/${row[0]}" class="action-icon">
                        <i class="mdi mdi-eye"></i>
                    </a>

                    <a href="/admin/artist-shows/${row[0]}/edit" class="action-icon">
                        <i class="mdi mdi-pencil"></i>
                    </a>

                    <a href="javascript:void(0)" class="action-icon delete-artist-show" data-id="${row[0]}">
                        <i class="mdi mdi-delete-outline text-danger"></i>
                    </a>
                `;
            }
        }
    ],

    order: [[9, 'desc']]
});


// ----------------------------
// DELETE MODAL
// ----------------------------

$(document).on("click", ".delete-artist-show", function(){

    let id = $(this).data("id");

    $(".deleteBtn").attr("data-uuid", id);

    $("#delete-alert-modal").modal("show");

});


// ----------------------------
// DELETE REQUEST
// ----------------------------

$(document).on("click", ".deleteBtn", function(){

    let id = $(this).attr("data-uuid");

    $.ajax({
        url: `/admin/artist-shows/${id}/delete`,
        type: "POST",
        data:{
            csrfmiddlewaretoken: $("input[name=csrfmiddlewaretoken]").val()
        },

        success:function(response){

            $("#delete-alert-modal").modal("hide");
            artist_shows_table.ajax.reload(null,false);
            toastr.success(response.message);
        }
    });

});

});