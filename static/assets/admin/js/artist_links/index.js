$(document).ready(function () {

let artist_links_table = $('#admin-artist-links-list').DataTable({

    serverSide: true,
    sAjaxSource: admin_artist_links_list,

    columns: [
        { name: "uuid", data: 0, visible: false },
        { name: "artist__name", data: 1 },
        { 
            name: "platform", 
            data: 2,
            render: function(data) {
                if (!data) return "------";
                let words = data.split(" ");
                return words.slice(0, 3).join(" ") + (words.length > 3 ? "..." : "");
            }
        },
        {
            name: "url",
            data: 3,
            render: function(data) {
                return `<a href="${data}" target="_blank" class="badge bg-success">Visit</a>`;
            }
        },
        { 
            name: "label", 
            data: 4,
            render: function(data) {
                if (!data) return "------";
                let words = data.split(" ");
                return words.slice(0, 3).join(" ") + (words.length > 3 ? "..." : "");
            }
        },
        {
            name: "created_at",
            data: 5,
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
                    <a href="/admin/artist-links/${row[0]}" class="action-icon">
                        <i class="mdi mdi-eye"></i>
                    </a>

                    <a href="/admin/artist-links/${row[0]}/edit" class="action-icon">
                        <i class="mdi mdi-pencil"></i>
                    </a>

                    <a href="javascript:void(0)" class="action-icon delete-artist-link" data-id="${row[0]}">
                        <i class="mdi mdi-delete-outline text-danger"></i>
                    </a>
                `;
            }
        }
    ],

    order: [[5, 'desc']]
});


// ----------------------------
// DELETE MODAL
// ----------------------------

$(document).on("click", ".delete-artist-link", function(){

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
        url: `/admin/artist-links/${id}/delete`,
        type: "POST",
        data:{
            csrfmiddlewaretoken: $("input[name=csrfmiddlewaretoken]").val()
        },

        success:function(data){

            $("#delete-alert-modal").modal("hide");

            artist_links_table.ajax.reload(null,false);
            toastr.success(data.message);

        }
    });

});

});