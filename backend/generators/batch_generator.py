import threading


class BatchGenerator:
    def __init__(self, worker):
        self.worker = worker

    def run_async(self, job_id):
        thread = threading.Thread(target=self.worker, args=(job_id,), daemon=True)
        thread.start()
        return thread
