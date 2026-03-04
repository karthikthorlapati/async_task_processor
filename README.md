# Scalable Asynchronous Task Processor

A robust, fault-tolerant background task processing system leveraging Redis as a message broker. This project demonstrates a decoupled microservices architecture with a FastAPI producer and a multi-threaded Python worker consumer.

## Setup Guide

### Prerequisites
* Docker
* Docker Compose

### Running the System Locally

1. Clone the repository and navigate to the root directory.
2. Build and start the containers using Docker Compose:
   ```bash
   docker-compose up --build