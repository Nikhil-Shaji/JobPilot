from job_queue.job_queue import get_pending_jobs, queue_status


print(
    queue_status()
)


jobs = get_pending_jobs()


for job in jobs:

    print(
        job["file"]
    )