$(document).ready(function () {

let lyrics_table = $('#admin-songs-list').DataTable({

    serverSide: true,
    sAjaxSource: admin_lyrics_list,

    columns: [
        { name: "uuid", data: 0, visible: false },
        { name: "song", data: 1 },
        { name: "language", data: 2 },
        {
            name: "created_at",
            data: 3,
            render: function (data, type, row) {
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
            render: function(data, type, row){
                return `
                    <a href="/admin/lyrics/${row[0]}" class="action-icon">
                        <i class="mdi mdi-eye"></i>
                    </a>

                    <a href="/admin/lyrics/${row[0]}/edit" class="action-icon">
                        <i class="mdi mdi-pencil"></i>
                    </a>

                    <a href="javascript:void(0)" class="action-icon delete-lyrics" data-id="${row[0]}">
                        <i class="mdi mdi-delete-outline text-danger"></i>
                    </a>
                `;
            }
        }
    ],
    order: [[3, 'desc']]
});


$(document).on("click", ".delete-lyrics", function(){

    let id = $(this).data("id");

    $(".deleteBtn").attr("data-uuid", id);

    $("#delete-alert-modal").modal("show");

});



$(document).on("click", ".deleteBtn", function(){

    let id = $(this).attr("data-uuid");

    $.ajax({
        url: `/admin/lyrics/${id}/delete`,
        type: "POST",
        data:{
            csrfmiddlewaretoken: $("input[name=csrfmiddlewaretoken]").val()
        },

        success:function(data){

            $("#delete-alert-modal").modal("hide");

            lyrics_table.ajax.reload(null,false);
            toastr.success(data.message);

        }
    });

});

});