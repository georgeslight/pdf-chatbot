# Project Name

## Overview

This project is a web application where users can upload PDF files. The uploaded PDFs are stored in ChromaDB. A chatbot, configured with OpenAI, allows users to ask questions primarily about the content of the uploaded PDFs, without using any external information.

## Technologies Used

- **Frontend**: React, JavaScript, npm
- **Backend**: Python, pip
- **Deployment**: Kubernetes, Docker
- **Database**: ChromaDB
- **AI**: OpenAI

## Project Structure

- `frontend/`: Contains the React frontend application.
- `backend/`: Contains the Python backend application.
- `k8s/`: Contains Kubernetes configuration files.

## Getting Started

### Prerequisites

- Node.js and npm
- Python and pip
- Docker
- Kubernetes

### Installation

1. **Clone the repository**:
    ```sh
    git clone <repository-url>
    cd <repository-directory>
    ```

2. **Install frontend dependencies**:
    ```sh
    cd frontend
    npm install
    ```

3. **Install backend dependencies**:
    ```sh
    cd ../backend
    pip install -r requirements.txt
    ```

### Running the Application

1. **Start the frontend**:
    ```sh
    cd frontend
    npm start
    ```

2. **Start the backend**:
    ```sh
    cd ../backend
    python app.py
    ```

### Kubernetes Deployment

1. **Apply Kubernetes configurations**:
    ```sh
    kubectl apply -f k8s/
    ```

## Configuration

- **Environment Variables**: Use a `.env` file to configure environment variables for both frontend and backend.
- **Kubernetes Configurations**: Located in the `k8s/` directory.

## Contributing

1. Fork the repository.
2. Create a new branch (`git checkout -b feature-branch`).
3. Commit your changes (`git commit -m 'Add some feature'`).
4. Push to the branch (`git push origin feature-branch`).
5. Open a pull request.

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.