$(document).ready(function () {
    let check_status = $('.all-activity-level').val();
    $('.all-activity-level').on('change', function() {
        check_status = $(this).val();
        users_list_table.api().ajax.reload();
    });
    
    let users_list_table = $(document).find('#admin-users-agents-list').dataTable({
        serverSide: true,
        sAjaxSource: admin_users_list,
        fnServerParams: function (aoData) {
            aoData.push({ "name": "status", "value": check_status });
        },
        columns: [
            {name:"uuid", data:0, visible:false},
            {name: "name", data: 1,
                render: function(data, type, row){
                    return data ? data : "_____";
                }
            },
            {name: "username", data: 2},
            {name: "email", data: 3},
            {
                name: "is_active",
                data: 4,
                render: function (data, type, row) {
                    if (type === 'display') {
                        let checked;
                        if(row[4] === true){
                            checked = "checked";
                        }
                        return `<input type="checkbox" id="status_${row[0]}"  ${checked}  data-switch="bool" class="user_status" data-user_uuid="${row[0]}">
                        <label for="status_${row[0]}" data-on-label="Active" data-off-label="Inactive"></label>`;
                    }
                    return data;
                }
            },
            {
                name: "device_type",
                data: 5,
                render: function (data, type, row) {

                    if (type === 'display') {
                        if (data){
                            return `<span class="badge bg-danger">${data}</span>`
                        } else{
                            return 'Unknown'
                        }
                    }

                    return data;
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
                name: "last_login",
                data: 7,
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
                name:"action",
                data: null,
                render: function (data, type, row) {
                    if (type === 'display') {
                        return `<a href="users/${row[0]}" class="action-icon viewbtn"> <i class="mdi mdi-eye"></i></a>`;
                    }
                    return data;
                }
            }
        ],
        order: [[7, 'asc']],
    });

    $(document).on("change",".user_status",function(){
        let status = false;
        if($(this).is(':checked')){status = true;}
        let user_uuid = $(this).data("user_uuid");
        $.ajax({
            url: `/admin/users/status/${user_uuid}`,  
            type: 'POST',
            data:{"csrfmiddlewaretoken":$('input[name="csrfmiddlewaretoken"]').val(),status,user_uuid},
            success: function(data) {
                // console.log({data});
                if(data.success){
                    toastr.success(data.message); 
                }else{
                    toastr.error(data.error);
                }
            }  
        });
    });
});