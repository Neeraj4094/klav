$(document).ready(function () {

let songs_table = $('#admin-songs-list').dataTable({  // lowercase .dataTable()
    serverSide: true,
    sAjaxSource: admin_songs_list,
    columns: [
        { name: "id", data: 0, visible: false },
        { 
            name: "title", 
            data: 1,
            render: function(data) {
                if (!data) return "------";
                let words = data.split(" ");
                return words.slice(0, 3).join(" ") + (words.length > 3 ? "..." : "");
            }
        },
        { name: "artist", data: 2 },
        { 
            name: "album", 
            data: 3,
            render: function(data) {
                if (!data) return "------";
                let words = data.split(" ");
                return words.slice(0, 3).join(" ") + (words.length > 3 ? "..." : "");
            }
        },
        { name: "release_date", data: 4 },
        {
            name: "image",
            data: 5,
            render: function(data) {
                if (data) return `<img src="/media/${data}" width="40" height="40" style="border-radius:6px">`;
                return "-";
            }
        },
        {
                name: "created_at",
                data: 6,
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
            name: "action",
            data: null,
            render: function(data, type, row) {
                if (type === 'display') {
                    return `
                        <a href="/admin/songs/${row[0]}" class="action-icon"><i class="mdi mdi-eye"></i></a>
                        <a href="/admin/songs/${row[0]}/edit" class="action-icon"><i class="mdi mdi-pencil"></i></a>
                        <a href="javascript:void(0)" class="action-icon delete-song" data-id="${row[0]}">
                            <i class="mdi mdi-delete-outline text-danger"></i>
                        </a>
                    `;
                }
                return data;
            }
        }
    ],
    order: [[6, 'desc']]
});

$(document).on("click", ".delete-song", function(){

    let song_id = $(this).data("id");

    $(".deleteBtn").attr("data-uuid", song_id);

    $("#delete-alert-modal").modal("show");

});

$(document).on("click", ".deleteBtn", function(){

    let song_id = $(this).attr("data-uuid");

    if(!song_id){
        return;
    }

    $.ajax({
        url: `/admin/songs/${song_id}/delete`,
        type: "POST",
        data: {
            csrfmiddlewaretoken: $("input[name=csrfmiddlewaretoken]").val()
        },
        success: function(response){

            $("#delete-alert-modal").modal("hide");

            $(".deleteBtn").attr("data-uuid",""); // reset id

            songs_table.api().ajax.reload(null, false); // reload without resetting pagination
            toastr.success(response.message);

        },
        error: function(){
            alert("Something went wrong");
        }
    });

});

});