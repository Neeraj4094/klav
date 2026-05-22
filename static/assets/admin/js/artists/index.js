$(document).ready(function () {

    let artists_list_table = $('#admin-artists-list').dataTable({  // ← lowercase
        serverSide: true,
        sAjaxSource: admin_artists_list,  // ← sAjaxSource
        columns: [
            { name: "id", data: 0, visible: false },
            { name: "name", data: 1 },
            {
                name: "bio",
                data: 2,
                render: function(data) {
                    if (!data) return "-";
                    return data.length > 50 ? data.substring(0, 50) + "..." : data;
                }
            },
            {
                name: "avatar",
                data: 3,
                render: function(data) {
                    if (data) {
                        return `<img src="/media/${data}" width="40" height="40" style="border-radius:50%">`;
                    }
                    return "-";
                }
            },
            { name: "country", data: 4 },
            {
                name: "created_at",
                data: 5,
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
                            <a href="artists/${row[0]}" class="action-icon">
                                <i class="mdi mdi-eye"></i>
                            </a>
                        `;
                    }
                    return data;
                }
            }
        ],
        order: [[5, 'desc']],
    });
});