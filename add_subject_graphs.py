import os

TEMPLATE_PATH = r'c:/Users/admin/Desktop/College-ERP-main/main_app/templates/student_template/erpnext_student_home.html'

with open(TEMPLATE_PATH, 'r', encoding='utf-8') as f:
    content = f.read()

# 1. Add new chart canvases after the closing </div> of the first charts row
# The exact text we search for ends the first row and begins the endblock
old_end = '''    </div>
{% endblock content %}'''

new_end = '''    </div>

    <!-- Extra Graphs Row -->
    <div class="row mt-4">
        <div class="col-lg-6">
            <div class="erpnext-card">
                <div class="card-header">
                    <h5 class="card-title">Attendance % by Subject</h5>
                </div>
                <div class="card-body">
                    {% if total_attendance == 0 %}
                    <div class="text-center py-5">
                        <i class="fas fa-percentage fa-3x text-muted mb-3"></i>
                        <h5 class="text-muted">No data available</h5>
                    </div>
                    {% else %}
                    <canvas id="attendancePercentage" style="height: 300px; max-width: 100%;"></canvas>
                    {% endif %}
                </div>
        </div>

        <div class="col-lg-6">
            <div class="erpnext-card">
                <div class="card-header">
                    <h5 class="card-title">Subject Present Distribution</h5>
                </div>
                <div class="card-body">
                    {% if total_attendance == 0 %}
                    <div class="text-center py-5">
                        <i class="fas fa-chart-pie fa-3x text-muted mb-3"></i>
                        <h5 class="text-muted">No data available</h5>
                    </div>
                    {% else %}
                    <canvas id="subjectDistribution" style="height: 300px; max-width: 100%;"></canvas>
                    {% endif %}
                </div>
        </div>
</div>
{% endblock content %}'''

if old_end in content:
    content = content.replace(old_end, new_end)
    print("Added new chart HTML elements.")
else:
    print("ERROR: Could not find old_end block.")
    exit(1)

# 2. Add new chart JavaScript before the closing of the $(document).ready(function(){ block
# Find the end of the bar chart code and add new charts after it
old_script_end = '''        window.chartInstances.push(barChart);
    }
})
</script>'''

new_script_end = '''        window.chartInstances.push(barChart);
    }

    // --- NEW: Attendance Percentage by Subject (Horizontal Bar) ---
    var $attendancePercentage = $('#attendancePercentage');
    if ($attendancePercentage.length) {
        var pctData = [];
        for (var i = 0; i < subjects.length; i++) {
            var total = data_present[i] + data_absent[i];
            if (total === 0) {
                pctData.push(0);
            } else {
                pctData.push(Math.round((data_present[i] / total) * 100));
            }
        }
        var pctChart = new Chart($attendancePercentage.get(0).getContext('2d'), {
            type: 'bar',
            data: {
                labels: subjects,
                datasets: [{
                    label: 'Attendance %',
                    data: pctData,
                    backgroundColor: colors.primary,
                    borderColor: colors.primary,
                    borderWidth: 1,
                    borderRadius: 4
                }]
            },
            options: {
                indexAxis: 'y',
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: { display: false },
                    tooltip: {
                        callbacks: {
                            label: function(context) {
                                return context.parsed.x + '% Present';
                            }
                        }
                    }
                },
                scales: {
                    x: {
                        beginAtZero: true,
                        max: 100,
                        ticks: {
                            color: textColor,
                            callback: function(value) { return value + '%'; }
                        },
                        grid: { color: isDarkMode ? '#404040' : '#f1f3f4' }
                    },
                    y: {
                        ticks: { color: textColor },
                        grid: { display: false }
                    }
                }
            }
        });
        window.chartInstances.push(pctChart);
    }

    // --- NEW: Subject-wise Present Distribution (Doughnut) ---
    var $subjectDistribution = $('#subjectDistribution');
    if ($subjectDistribution.length) {
        var distChart = new Chart($subjectDistribution.get(0).getContext('2d'), {
            type: 'doughnut',
            data: {
                labels: subjects,
                datasets: [{
                                    data: data_present,
                    backgroundColor: [
                        '#5e64ff', '#28a745', '#dc3545',
                        '#ffc107', '#17a2b8', '#6f42c1'
                    ],
                    borderColor: isDarkMode ? '#1a1a1a' : '#ffffff',
                    borderWidth: 2
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                cutout: '60%',
                plugins: {
                    legend: {
                        display: true,
                        position: 'right',
                        labels: {
                            usePointStyle: true,
                            color: textColor,
                            font: { size: 11 }
                        }
                    },
                    tooltip: {
                        callbacks: {
                            label: function(context) {
                                var total = data_present.reduce(function(a, b) { return a + b; }, 0);
                                var val = context.parsed;
                                var pct = total ? Math.round((val / total) * 100) : 0;
                                return context.label + ': ' + val + ' Present (' + pct + '%)';
                            }
                        }
                    }
                }
            }
        });
        window.chartInstances.push(distChart);
    }
})
</script>'''

if old_script_end in content:
    content = content.replace(old_script_end, new_script_end)
    print("Added new chart JavaScript.")
else:
    print("ERROR: Could not find old_script_end block.")
    exit(1)

with open(TEMPLATE_PATH, 'w', encoding='utf-8') as f:
    f.write(content)

print("Done! Two new graphs added to Subject-wise Attendance section.")
