$(document).ready(function () {

let artist_merch_table = $('#admin-artist-merch-list').DataTable({

    serverSide: true,
    sAjaxSource: admin_artist_merch_list, // ✅ modern syntax

    columns: [
        { name: "uuid", data: 0, visible: false },
        { name: "artist__name", data: 1 },
        { 
            name: "title", 
            data: 2,
            render: function(data) {
                if (!data) return "------";
                let words = data.split(" ");
                return words.slice(0, 3).join(" ") + (words.length > 3 ? "..." : "");
            }
        },
        {
            name: "image",
            data: 3,
            orderable: false,
            render: function(data) {
                if (data) {
                    return `<img src="/media/${data}" width="40" height="40" style="border-radius:6px;object-fit:cover">`;
                }
                return "-";
            }
        },
        {
            name: "price",
            data: 4,
            render: function(data) {
                return data ? `$ ${data}` : "-";
            }
        },
        {
            name: "in_stock",
            data: 5,
            render: function(data) {
                if (data) {
                    return `<span class="badge bg-success">In Stock</span>`;
                }
                return `<span class="badge bg-danger">Out of Stock</span>`;
            }
        },
        {
            name: "created_at",
            data: 6, // ✅ FIXED INDEX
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
                    <a href="/admin/artist-merch/${row[0]}" class="action-icon">
                        <i class="mdi mdi-eye"></i>
                    </a>

                    <a href="/admin/artist-merch/${row[0]}/edit" class="action-icon">
                        <i class="mdi mdi-pencil"></i>
                    </a>

                    <a href="javascript:void(0)" class="action-icon delete-artist-merch" data-id="${row[0]}">
                        <i class="mdi mdi-delete-outline text-danger"></i>
                    </a>
                `;
            }
        }
    ],

    order: [[6, 'desc']] // ✅ sort by created_at

});


// ----------------------------
// DELETE MODAL
// ----------------------------
$(document).on("click", ".delete-artist-merch", function(){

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
        url: `/admin/artist-merch/${id}/delete`,
        type: "POST",
        data:{
            csrfmiddlewaretoken: $("input[name=csrfmiddlewaretoken]").val()
        },

        success:function(response){
            console.log(response);
            $("#delete-alert-modal").modal("hide");

            artist_merch_table.ajax.reload(null,false);
            toastr.success(response.message);


        }
    });

});

});